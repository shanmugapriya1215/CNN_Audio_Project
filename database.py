import sqlite3, os
from datetime import datetime

DB_PATH = 'monitorai.db'

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT DEFAULT 'viewer',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS predictions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        model_type TEXT,
        filename TEXT,
        prediction TEXT,
        confidence REAL,
        risk_level TEXT,
        suggestions TEXT,
        fault_type TEXT,
        health_score REAL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS live_metrics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cpu_usage REAL,
        cpu_temp REAL,
        clock_speed REAL,
        cache_miss_rate REAL,
        power_consumption REAL,
        status TEXT,
        confidence REAL,
        health_score REAL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')

    # Default admin user insert
    try:
        c.execute("INSERT OR IGNORE INTO users (username, password, role) VALUES (?,?,?)",
                  ('admin','admin123','admin'))
        c.execute("INSERT OR IGNORE INTO users (username, password, role) VALUES (?,?,?)",
                  ('operator','op123','operator'))
        c.execute("INSERT OR IGNORE INTO users (username, password, role) VALUES (?,?,?)",
                  ('viewer','view123','viewer'))
    except:
        pass

    conn.commit()
    conn.close()
    print("[DB] monitorai.db initialized")

def save_prediction(username, model_type, filename, prediction, confidence,
                    risk_level, suggestions, fault_type='', health_score=0):
    conn = get_conn()
    conn.execute('''INSERT INTO predictions
        (username, model_type, filename, prediction, confidence, risk_level,
         suggestions, fault_type, health_score, created_at)
        VALUES (?,?,?,?,?,?,?,?,?,?)''',
        (username, model_type, filename, prediction, confidence, risk_level,
         str(suggestions), fault_type, health_score,
         datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    conn.commit()
    conn.close()

def save_live_metric(cpu, temp, clock, cache, power, status, confidence, health_score):
    conn = get_conn()
    conn.execute('''INSERT INTO live_metrics
        (cpu_usage, cpu_temp, clock_speed, cache_miss_rate, power_consumption,
         status, confidence, health_score, created_at)
        VALUES (?,?,?,?,?,?,?,?,?)''',
        (cpu, temp, clock, cache, power, status, confidence, health_score,
         datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
    conn.commit()
    conn.close()

def get_predictions(limit=50):
    conn = get_conn()
    rows = conn.execute(
        'SELECT * FROM predictions ORDER BY created_at DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_live_history(limit=100):
    conn = get_conn()
    rows = conn.execute(
        'SELECT * FROM live_metrics ORDER BY created_at DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_user(username):
    conn = get_conn()
    row = conn.execute('SELECT * FROM users WHERE username=?', (username,)).fetchone()
    conn.close()
    return dict(row) if row else None

def create_user(username, password, role='viewer'):
    conn = get_conn()
    try:
        conn.execute('INSERT INTO users (username, password, role) VALUES (?,?,?)',
                     (username, password, role))
        conn.commit()
        conn.close()
        return True
    except:
        conn.close()
        return False

def get_all_users():
    conn = get_conn()
    rows = conn.execute('SELECT id,username,role,created_at FROM users').fetchall()
    conn.close()
    return [dict(r) for r in rows]

