import os, json, io, csv, random, threading, logging
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import librosa
import psutil
import bcrypt
from datetime import datetime
from functools import wraps
from collections import deque
from flask import (Flask, render_template, request, jsonify,
                   session, redirect, url_for, Response, send_file)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

try:
    from flask_socketio import SocketIO, emit
except ImportError:
    SocketIO = None
    emit = None

class _DummySocketIO:
    def on(self, event):
        def decorator(fn):
            return fn
        return decorator
    def emit(self, *args, **kwargs):
        return None
    def run(self, *args, **kwargs):
        return None

from werkzeug.utils import secure_filename

from database import (init_db, save_prediction, save_live_metric,
                       get_predictions, get_live_history,
                       get_user, create_user, get_all_users,
                       hash_password, verify_password)

from features import (compute_health_score, compute_audio_health,
                       identify_server_fault, explain_anomaly,
                       forecaster, AUDIO_FAULT_TYPES)

app = Flask(__name__)

# Require SECRET_KEY from environment for production security
secret_key = os.environ.get('SECRET_KEY')
if not secret_key:
    raise ValueError("CRITICAL: SECRET_KEY environment variable not set. "
                    "Set it before running: export SECRET_KEY='your-secure-key'")
app.secret_key = secret_key

# Restrict CORS to specific origins
cors_origins = os.environ.get('CORS_ORIGINS', 'http://localhost:5000,http://localhost:3000').split(',')
if SocketIO is not None:
    socketio = SocketIO(app, cors_allowed_origins=cors_origins, async_mode='threading')
else:
    socketio = _DummySocketIO()

UPLOAD_FOLDER = 'uploads'
FEATURES = ['cpu_usage','cpu_temp','clock_speed','cache_miss_rate','power_consumption']
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs('logs', exist_ok=True)  # Ensure logs directory exists
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
device = torch.device('cpu')
init_db()
logger.info("Application initialized successfully")

class AudioCNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.conv1=nn.Conv2d(1,16,3,padding=1); self.bn1=nn.BatchNorm2d(16)
        self.conv2=nn.Conv2d(16,32,3,padding=1); self.bn2=nn.BatchNorm2d(32)
        self.pool=nn.MaxPool2d(2,2); self.relu=nn.ReLU(); self.drop=nn.Dropout(0.5)
        self.fc1=nn.Linear(32*16*32,64); self.fc2=nn.Linear(64,2)
    def forward(self,x):
        x=self.pool(self.relu(self.bn1(self.conv1(x))))
        x=self.pool(self.relu(self.bn2(self.conv2(x))))
        return self.fc2(self.drop(self.relu(self.fc1(x.view(x.size(0),-1)))))

class ServerLSTM(nn.Module):
    def __init__(self):
        super().__init__()
        self.lstm=nn.LSTM(5,64,2,batch_first=True,dropout=0.3)
        self.fc1=nn.Linear(64,32); self.fc2=nn.Linear(32,1); self.relu=nn.ReLU()
    def forward(self,x):
        out,_=self.lstm(x)
        return self.fc2(self.relu(self.fc1(out[:,-1,:])))

audio_model=AudioCNN().to(device); lstm_model=ServerLSTM().to(device)
try: audio_model.load_state_dict(torch.load('models/audio_model.pt',map_location=device)); audio_model.eval()
except Exception as e: print(f"[WARN] Audio: {e}")
try: lstm_model.load_state_dict(torch.load('models/timeseries_lstm.pt',map_location=device)); lstm_model.eval()
except Exception as e: print(f"[WARN] LSTM: {e}")
try:    audio_mean=float(np.load('models/mean.npy')); audio_std=float(np.load('models/std.npy'))
except: audio_mean=0.0; audio_std=1.0
try:    lstm_mean=np.load('models/mean_lstm.npy').astype(np.float32); lstm_std=np.load('models/std_lstm.npy').astype(np.float32)
except: lstm_mean=np.zeros(5,dtype=np.float32); lstm_std=np.ones(5,dtype=np.float32)

live_buffer=deque(maxlen=10); live_raw=deque(maxlen=60); live_clients=0

def login_required(f):
    @wraps(f)
    def d(*a,**k):
        if 'user' not in session: return redirect(url_for('login'))
        return f(*a,**k)
    return d

def role_required(*roles):
    def dec(f):
        @wraps(f)
        def d(*a,**k):
            if 'user' not in session: return jsonify({'error':'Login required'}),401
            u=get_user(session['user'])
            if not u or u['role'] not in roles: return jsonify({'error':'Access denied'}),403
            return f(*a,**k)
        return d
    return dec

def allowed_file(filename,exts): return '.' in filename and filename.rsplit('.',1)[1].lower() in exts

def preprocess_audio(fp):
    y,sr=librosa.load(fp,sr=22050,duration=3.0)
    y=np.pad(y,(0,max(0,66150-len(y))))[:66150]
    mel=librosa.power_to_db(librosa.feature.melspectrogram(y=y,sr=sr,n_mels=64),ref=np.max)
    return torch.FloatTensor((mel-audio_mean)/(audio_std+1e-8)).unsqueeze(0).unsqueeze(0)

def load_log_dataframe(fp):
    df = pd.read_csv(fp)
    known = {
        'cpu usage (%)': 'cpu_usage',
        'cpu temperature (°c)': 'cpu_temp',
        'clock speed (ghz)': 'clock_speed',
        'cache miss rate (%)': 'cache_miss_rate',
        'power consumption (w)': 'power_consumption',
        'cpu_usage': 'cpu_usage',
        'cpu_temp': 'cpu_temp',
        'clock_speed': 'clock_speed',
        'cache_miss_rate': 'cache_miss_rate',
        'power_consumption': 'power_consumption',
        'cpu usage': 'cpu_usage',
        'cpu temperature': 'cpu_temp',
        'clock speed': 'clock_speed',
        'cache miss rate': 'cache_miss_rate',
        'power consumption': 'power_consumption',
    }

    def normalize_name(col):
        k = col.strip().lower()
        if k in known:
            return known[k]
        k2 = k.replace('(', '').replace(')', '').replace('°c', '').replace('%', '').replace('ghz', '').replace('w', '')
        k2 = ' '.join(k2.split())
        return known.get(k2, None)

    rename_map = {}
    for c in df.columns:
        std = normalize_name(c)
        if std:
            rename_map[c] = std

    if rename_map:
        df = df.rename(columns=rename_map)

    missing = [f for f in FEATURES if f not in df.columns]
    if missing:
        raise ValueError(f"CSV missing required columns: {', '.join(missing)}")

    return df


def preprocess_csv(fp):
    df = load_log_dataframe(fp)
    df = df[FEATURES].tail(10)
    if len(df) < 10:
        df = pd.concat([df.iloc[[0]]] * (10 - len(df)) + [df], ignore_index=True)

    arr = (df.values.astype(np.float32) - lstm_mean) / (lstm_std + 1e-8)
    return torch.FloatTensor(arr).unsqueeze(0)


def get_suggestions(label,conf):
    if 'ANOMALY' in label or 'FAULTY' in label:
        if conf>=85: return ["Immediate cooling required! Check thermal logs.",
                             "Kill non-essential processes to reduce load.",
                             "Enable load balancing — switch to backup servers.",
                             "Alert system administrator immediately."]
        return ["Improve ventilation and monitor cron jobs.",
                "Check for memory leaks or stuck processes.",
                "Schedule preventive maintenance within 48 hours.",
                "Run full hardware diagnostics."]
    return ["System operating safely at peak efficiency.",
            "Continue standard weekly automated backups.",
            "Maintain server room temperature 18C-24C.",
            "No immediate action required."]

def get_risk_level(label,conf):
    # Provide explicit LOW / MEDIUM / HIGH risk bands across both models
    if 'ANOMALY' in label or 'FAULTY' in label:
        if conf >= 85:
            return 'HIGH RISK'
        if conf >= 55:
            return 'MEDIUM RISK'
        return 'LOW RISK'

    # Non-anomaly (normal server behavior)
    if conf >= 85:
        return 'LOW RISK'
    if conf >= 60:
        return 'MEDIUM RISK'
    return 'HIGH RISK'

def get_live_metrics():
    freq=psutil.cpu_freq(); clock=(freq.current/1000.0) if freq else random.uniform(2.0,3.5)
    temp=random.uniform(45,75)
    sensors_fn = getattr(psutil, 'sensors_temperatures', None)
    if callable(sensors_fn):
        try:
            s = sensors_fn()
            if isinstance(s, dict):
                for v in s.values():
                    if v:
                        temp = v[0].current
                        break
        except Exception:
            pass
    return {k:round(v,3) for k,v in {'cpu_usage':psutil.cpu_percent(0.1),'cpu_temp':temp,
        'clock_speed':clock,'cache_miss_rate':random.uniform(2,25),
        'power_consumption':random.uniform(60,300)}.items()}

@app.after_request
def nc(r): r.headers['Cache-Control']='no-store,no-cache,must-revalidate'; return r

@app.route('/')
@login_required
def index():
    u=get_user(session['user'])
    if not u:
        session.pop('user',None)
        return redirect(url_for('login'))
    return render_template('index.html',user=u['username'],role=u['role'])

@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        u = request.form.get('username','').strip()
        p = request.form.get('password','').strip()
        
        # Input validation
        if not u or not p:
            logger.warning(f"Login attempt with missing credentials from {request.remote_addr}")
            return render_template('login.html', error='Username and password required.')
        if len(u) > 50 or len(p) > 128:
            logger.warning(f"Login attempt with oversized input from {request.remote_addr}")
            return render_template('login.html', error='Invalid credentials.')
        
        user = get_user(u)
        # Use bcrypt to verify password
        if user and verify_password(p, user['password']):
            session['user'] = u
            logger.info(f"Successful login for user: {u}")
            return redirect(url_for('index'))
        
        logger.warning(f"Failed login attempt for user: {u} from {request.remote_addr}")
        return render_template('login.html', error='Invalid credentials.')
    return render_template('login.html')

@app.route('/signup',methods=['GET','POST'])
def signup():
    if request.method=='POST':
        u = request.form.get('username','').strip()
        p = request.form.get('password','').strip()
        
        # Input validation
        if not u or not p:
            logger.warning(f"Signup attempt with missing fields from {request.remote_addr}")
            return render_template('signup.html', error='All fields required.')
        if len(u) < 3 or len(u) > 50:
            logger.warning(f"Signup attempt with invalid username length: {len(u)}")
            return render_template('signup.html', error='Username must be 3-50 characters.')
        if len(p) < 8 or len(p) > 128:
            logger.warning(f"Signup attempt with weak password from {request.remote_addr}")
            return render_template('signup.html', error='Password must be 8-128 characters.')
        if not u.isalnum():
            logger.warning(f"Signup attempt with non-alphanumeric username: {u}")
            return render_template('signup.html', error='Username must be alphanumeric.')
        
        if not create_user(u, p, 'viewer'):
            logger.warning(f"Signup failed - username already exists: {u}")
            return render_template('signup.html', error='Username already exists.')
        
        session['user'] = u
        logger.info(f"New user created and logged in: {u}")
        return redirect(url_for('index'))
    return render_template('signup.html')

@app.route('/logout')
def logout(): session.pop('user',None); return redirect(url_for('login'))

@app.route('/predict_audio',methods=['POST'])
@login_required
def predict_audio():
    if 'file' not in request.files: return jsonify({'error':'No file'}),400
    f=request.files['file']
    filename = secure_filename(f.filename or '')
    if not filename or not allowed_file(filename,{'wav'}):
        return jsonify({'error':'Upload valid .wav file'}),400

    fp=os.path.join(UPLOAD_FOLDER, filename)
    f.save(fp)
    try:
        tensor=preprocess_audio(fp)
        with torch.no_grad():
            out=audio_model(tensor); probs=torch.softmax(out/2.5,dim=1)
            pred=int(torch.argmax(probs,dim=1).item()); conf=round(float(probs[0, pred].item())*100,2)
        label='FAULTY SOUND' if pred==1 else 'NORMAL SOUND'
        fault=AUDIO_FAULT_TYPES.get(pred,'Unknown')
        risk=get_risk_level(label,conf); sugg=get_suggestions(label,conf)
        health=compute_audio_health(label,conf)
        y,sr=librosa.load(fp,sr=22050,duration=3.0)
        y=np.pad(y,(0,max(0,66150-len(y))))[:66150]
        mel=librosa.power_to_db(librosa.feature.melspectrogram(y=y,sr=sr,n_mels=64),ref=np.max).tolist()
        save_prediction(session['user'],'audio',filename,label,conf,risk,sugg,fault,int(health) if health else 0)
        return jsonify({'prediction':label,'confidence':conf,'risk_level':risk,'suggestions':sugg,
                        'fault_type':fault,'health_score':health,'mel_data':mel})
    except Exception as e: return jsonify({'error':str(e)}),500
    finally:
        if os.path.exists(fp): os.remove(fp)

@app.route('/predict_log',methods=['POST'])
@login_required
def predict_log():
    if 'file' not in request.files: return jsonify({'error':'No file'}),400
    f=request.files['file']
    filename=secure_filename(f.filename or '')
    if not filename or not allowed_file(filename,{'csv'}):
        return jsonify({'error':'Upload valid .csv file'}),400
    fp=os.path.join(UPLOAD_FOLDER,filename); f.save(fp)
    try:
        tensor=preprocess_csv(fp)
        with torch.no_grad(): prob=float(torch.sigmoid(lstm_model(tensor)/3.0).item())
        if prob>0.5: label,conf='ANOMALY DETECTED',round(prob*100,2)
        else:        label,conf='SYSTEM NORMAL',round((1-prob)*100,2)
        df=load_log_dataframe(fp)[FEATURES]
        metrics=df.tail(1).to_dict('records')[0]
        fault=identify_server_fault(metrics); risk=get_risk_level(label,conf)
        sugg=get_suggestions(label,conf); health=compute_health_score(metrics,label,conf)
        expl=explain_anomaly(metrics,conf)
        save_prediction(session['user'],'server',filename,label,conf,risk,sugg,fault,int(health) if health else 0)
        return jsonify({'prediction':label,'confidence':conf,'risk_level':risk,'suggestions':sugg,
                        'fault_type':fault,'health_score':health,'explanation':expl,'metrics':metrics})
    except Exception as e: return jsonify({'error':str(e)}),500
    finally:
        if os.path.exists(fp): os.remove(fp)

@app.route('/compare_logs',methods=['POST'])
@login_required
def compare_logs():
    if 'file1' not in request.files or 'file2' not in request.files:
        return jsonify({'error':'Upload two CSV files'}),400
    results=[]
    for key in ('file1','file2'):
        f=request.files[key]; filename=secure_filename(f.filename or '')
        if not filename or not allowed_file(filename,{'csv'}):
            return jsonify({'error':'Upload valid CSV files'}),400
        fp=os.path.join(UPLOAD_FOLDER,filename); f.save(fp)
        try:
            tensor=preprocess_csv(fp)
            with torch.no_grad(): prob=float(torch.sigmoid(lstm_model(tensor)/3.0).item())
            if prob>0.5: label,conf='ANOMALY DETECTED',round(prob*100,2)
            else:        label,conf='SYSTEM NORMAL',round((1-prob)*100,2)
            df=load_log_dataframe(fp)[FEATURES]
            metrics={k:round(v,2) for k,v in df.mean().to_dict().items()}
            health=compute_health_score(metrics,label,conf)
            results.append({'filename':filename,'prediction':label,'confidence':conf,
                            'risk_level':get_risk_level(label,conf),'health_score':health,
                            'fault_type':identify_server_fault(metrics),'avg_metrics':metrics})
        finally:
            if os.path.exists(fp): os.remove(fp)
    return jsonify({'file1':results[0],'file2':results[1]})

@app.route('/api/live_monitor')
@login_required
def live_monitor():
    metrics=get_live_metrics(); live_buffer.append([metrics[k] for k in FEATURES])
    live_raw.append({**metrics,'ts':datetime.now().strftime('%H:%M:%S')})
    status='BUFFERING'; conf=0.0
    if len(live_buffer)==10:
        try:
            arr=np.array(list(live_buffer),dtype=np.float32)
            arr=(arr-lstm_mean)/(lstm_std+1e-8)
            with torch.no_grad(): prob=torch.sigmoid(lstm_model(torch.FloatTensor(arr).unsqueeze(0))/3.0).item()
            if prob>0.5: status,conf='ANOMALY DETECTED',round(prob*100,2)
            else:        status,conf='SYSTEM NORMAL',round((1-prob)*100,2)
        except Exception as e: print(f"Live err: {e}")
    risk=get_risk_level(status,conf); health=compute_health_score(metrics,status,conf)
    forecaster.add(health,'ANOMALY' in status)
    save_live_metric(metrics['cpu_usage'],metrics['cpu_temp'],metrics['clock_speed'],
                     metrics['cache_miss_rate'],metrics['power_consumption'],status,conf,health)
    return jsonify({'status':status,'confidence':conf,'risk_level':risk,'metrics':metrics,
                    'suggestions':get_suggestions(status,conf),'health_score':health,
                    'fault_type':identify_server_fault(metrics),
                    'explanation':explain_anomaly(metrics,conf),
                    'forecast':forecaster.forecast(5)})

@app.route('/api/chart_history')
@login_required
def chart_history(): return jsonify({'data':list(live_raw)})

@app.route('/api/history')
@login_required
def history(): return jsonify({'predictions':get_predictions(int(request.args.get('limit',50)))})

@app.route('/api/export/csv')
@login_required
def export_csv():
    rows=get_predictions(200); out=io.StringIO()
    w=csv.DictWriter(out,fieldnames=['id','username','model_type','filename','prediction',
                      'confidence','risk_level','fault_type','health_score','created_at'])
    w.writeheader(); w.writerows(rows); out.seek(0)
    return Response(out.getvalue(),mimetype='text/csv',
                    headers={'Content-Disposition':'attachment;filename=monitorai_report.csv'})

@app.route('/api/export/pdf')
@login_required
def export_pdf():
    try:
        from fpdf import FPDF
    except ImportError:
        return jsonify({'error':'Run: pip install fpdf2'}),500
    rows = get_predictions(50)
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font('Arial','B',16)
    pdf.cell(0,10,'MonitorAI - Anomaly Detection Report',ln=True,align='C')
    pdf.set_font('Arial','',10)
    pdf.cell(0,8,f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} | Records: {len(rows)}',ln=True,align='C')
    pdf.ln(4)
    hdrs=['Time','Type','Prediction','Conf','Risk','Health']; wds=[36,20,52,22,28,22]
    pdf.set_fill_color(30,30,60); pdf.set_text_color(255,255,255); pdf.set_font('Arial','B',9)
    for h,w in zip(hdrs,wds): pdf.cell(w,8,h,1,0,'C',True)
    pdf.ln(); pdf.set_text_color(0,0,0); pdf.set_font('Arial','',8)
    for i,r in enumerate(rows):
        if i%2==0:
            pdf.set_fill_color(245,245,250)
        else:
            pdf.set_fill_color(255,255,255)
        vals=[r['created_at'][11:19] if r['created_at'] else '—',r['model_type'],
              r['prediction'][:24],f"{r['confidence']:.1f}%",r['risk_level'],f"{r['health_score']:.0f}"]
        for v,w in zip(vals,wds):
            pdf.cell(w,7,str(v),1,0,'C',True)
        pdf.ln()
    buf=io.BytesIO(pdf.output(dest='S'))
    return send_file(buf,mimetype='application/pdf',as_attachment=True,download_name='monitorai_report.pdf')

@app.route('/api/users')
@role_required('admin')
@login_required
def api_users(): return jsonify({'users':get_all_users()})

@app.route('/api/retrain',methods=['POST'])
@role_required('admin','operator')
@login_required
def retrain():
    def run():
        try:
            import subprocess
            subprocess.run(['python','audio_model.py'],check=True)
            subprocess.run(['python','train_lstm.py'],check=True)
            socketio.emit('retrain_done',{'status':'success','message':'Models retrained successfully!'})
        except Exception as e:
            socketio.emit('retrain_done',{'status':'error','message':str(e)})
    threading.Thread(target=run,daemon=True).start()
    return jsonify({'message':'Retraining started. Watch for socket notification.'})

@socketio.on('connect')
def ws_connect(): global live_clients; live_clients+=1; print(f"[WS] +1 = {live_clients}")

@socketio.on('disconnect')
def ws_disconnect(): global live_clients; live_clients-=1; print(f"[WS] -1 = {live_clients}")

def live_push_loop():
    import time
    while True:
        time.sleep(3)
        if live_clients>0:
            try:
                m=get_live_metrics(); live_buffer.append([m[k] for k in FEATURES])
                live_raw.append({**m,'ts':datetime.now().strftime('%H:%M:%S')})
                status='BUFFERING'; conf=0.0
                if len(live_buffer)==10:
                    arr=(np.array(list(live_buffer),dtype=np.float32)-lstm_mean)/(lstm_std+1e-8)
                    with torch.no_grad(): prob=torch.sigmoid(lstm_model(torch.FloatTensor(arr).unsqueeze(0))/3.0).item()
                    if prob>0.5: status,conf='ANOMALY DETECTED',round(prob*100,2)
                    else:        status,conf='SYSTEM NORMAL',round((1-prob)*100,2)
                health=compute_health_score(m,status,conf); forecaster.add(health,'ANOMALY' in status)
                save_live_metric(m['cpu_usage'],m['cpu_temp'],m['clock_speed'],
                                 m['cache_miss_rate'],m['power_consumption'],status,conf,health)
                socketio.emit('live_update',{'status':status,'confidence':conf,
                    'risk_level':get_risk_level(status,conf),'metrics':m,'health_score':health,
                    'fault_type':identify_server_fault(m),'forecast':forecaster.forecast(5),
                    'suggestions':get_suggestions(status,conf),'explanation':explain_anomaly(m,conf)})
            except Exception as e: print(f"[WS push err] {e}")

threading.Thread(target=live_push_loop,daemon=True).start()

if __name__=='__main__':
    socketio.run(app,debug=True,port=5000,allow_unsafe_werkzeug=True)