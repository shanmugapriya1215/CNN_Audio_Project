# MonitorAI: Server Room Health Monitoring System

A comprehensive real-time server health and audio fault detection system using hybrid deep learning models (CNN + LSTM) and Flask web interface.

## 🎯 Overview

**MonitorAI** is an intelligent monitoring system designed for SRE/DevOps teams to detect server room anomalies through:
- **Audio Fault Detection**: CNN-based audio analysis to identify unusual sounds indicating hardware failure
- **Server Telemetry Analysis**: LSTM-based time-series anomaly detection on system metrics
- **Real-time Dashboard**: Interactive web interface with live monitoring and alerts
- **Dual Model Pipeline**: Combined predictions for comprehensive server health assessment

## ✨ Key Features

- 🔊 **Audio Anomaly Detection** - CNN model analyzes audio waveforms/mel-spectrograms to classify normal vs faulty equipment sounds
- 📊 **Telemetry Monitoring** - LSTM model detects anomalies in server performance metrics (CPU, memory, disk, etc.)
- 🌐 **Web Dashboard** - Real-time visualization of server health status and anomalies
- 🔐 **User Authentication** - Secure login/signup system with user session management
- 📱 **Responsive UI** - Modern, mobile-friendly interface with real-time updates via WebSocket
- 📈 **Risk Scoring** - Multi-level risk assessment (normal, medium, high-risk)
- 📝 **Database Persistence** - SQLite-based storage for historical data and model predictions
- 🔔 **Alert System** - Real-time notifications for detected anomalies

## 🏗️ Architecture

### Models

**CNN for Audio Classification**
```
Input (Audio Waveform/Mel-Spectrogram)
  ↓
Conv1D Layers (Feature Extraction)
  ↓
Max Pooling
  ↓
Flatten
  ↓
Dense Layers
  ↓
Output (Binary: Normal/Faulty)
```

**LSTM for Time-Series Anomaly Detection**
```
Input (Server Metrics Sequence)
  ↓
LSTM Layers (Temporal Pattern Learning)
  ↓
Dense Layers
  ↓
Output (Anomaly Score)
```

## 📁 Project Structure

```
CNN_Audio_Project/
├── app.py                    # Main Flask application
├── audio_model.py            # CNN model definition and training
├── train_lstm.py             # LSTM model definition and training
├── database.py               # SQLite database utilities
├── features.py               # Feature extraction and risk scoring
├── generate_audio.py         # Audio data generation utilities
├── generate_logs.py          # Log generation utilities
├── test_audio.py             # Audio model testing
├── requirements.txt          # Python dependencies
├── models/                   # Pre-trained model weights
│   ├── audio_model.pt        # CNN weights
│   ├── timeseries_lstm.pt    # LSTM weights
│   └── *.npy                 # Normalization statistics
├── templates/                # HTML templates
│   ├── index.html           # Main dashboard
│   ├── login.html           # Login page
│   └── signup.html          # Sign-up page
├── static/                   # CSS, JavaScript, assets
│   ├── style.css            # Styling
│   ├── sw.js                # Service worker
│   └── manifest.json        # PWA manifest
├── audio_data/              # Training and test audio files
│   ├── train_normal/        # Normal equipment sounds
│   ├── train_faulty/        # Faulty equipment sounds
│   ├── normal/              # Test normal audio
│   ├── faulty/              # Test faulty audio
│   └── test_files/          # Additional test data
├── server_data/             # Server telemetry CSV files
│   ├── normal.csv           # Normal server metrics
│   ├── anomaly.csv          # Anomalous metrics
│   └── test_*.csv           # Test data by risk level
└── uploads/                 # Runtime file uploads directory
```

## 🚀 Installation

### Prerequisites
- Python 3.8 or higher
- pip package manager
- Audio input device (optional, for real-time audio capture)

### Steps

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/CNN_Audio_Project.git
   cd CNN_Audio_Project
   ```

2. **Create virtual environment**
   ```bash
   python -m venv .venv
   
   # Windows
   .venv\Scripts\activate
   
   # macOS/Linux
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize database** (if needed)
   ```bash
   python -c "from database import init_db; init_db()"
   ```

## 🎮 Usage

### Running the Application

```bash
# Start the Flask server
python app.py
```

The application will be available at `http://localhost:5000`

### Web Dashboard

1. **Sign Up**: Create a new account
2. **Log In**: Access the dashboard with your credentials
3. **Monitor**: View real-time server health status
4. **Upload**: Upload audio files or server logs for analysis
5. **View Results**: Check predictions and risk assessments

### Command-Line Testing

**Test Audio Model**
```bash
python test_audio.py
```

**Train Audio Model**
```bash
python audio_model.py
```

**Train LSTM Model**
```bash
python train_lstm.py
```

**Generate Test Data**
```bash
python generate_audio.py
python generate_logs.py
```

## 📦 Dependencies

Core dependencies:
- **torch**: Deep learning framework
- **torchaudio**: Audio processing
- **flask**: Web framework
- **flask-socketio**: Real-time WebSocket communication
- **librosa**: Audio analysis
- **scikit-learn**: Machine learning utilities
- **numpy/pandas**: Data processing
- **psutil**: System monitoring

See `requirements.txt` for complete list with versions.

## 🔧 Configuration

### Environment Variables (if using `.env`)
```
FLASK_ENV=development
SECRET_KEY=your-secret-key
DATABASE_URL=sqlite:///app.db
```

### Model Paths
- Audio model weights: `models/audio_model.pt`
- LSTM weights: `models/timeseries_lstm.pt`
- Normalization stats: `models/*.npy`

## 📊 Data Formats

### Audio Data
- Format: WAV files
- Sample Rate: 22,050 Hz (configurable)
- Duration: Variable
- Channels: Mono or Stereo

### Server Metrics CSV
```csv
timestamp,cpu,memory,disk,network_in,network_out
2026-06-17T10:00:00,45.2,62.1,78.5,1024,2048
```

## 🤖 Model Performance

- **Audio Classification**: Binary classification (Normal/Faulty)
  - Training metrics tracked in model history
  - Evaluation on test_*.csv datasets

- **Time-Series Anomaly Detection**: Sequence-based anomaly scoring
  - Detects temporal patterns
  - Risk levels: Normal, Medium, High

## 🐛 Troubleshooting

### Common Issues

**Port Already in Use**
```bash
# Change port in app.py or use
python app.py --port 5001
```

**Model Files Not Found**
- Ensure `models/` directory exists with pre-trained weights
- Run training scripts if models missing: `python audio_model.py`

**Audio Device Not Available**
- Check audio input devices and permissions
- Use file upload as alternative for audio analysis

**Database Errors**
- Delete existing `app.db` and reinitialize
- Check database.py for SQLite setup

## 📝 License

This project is licensed under the MIT License - see LICENSE file for details.

## 👥 Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📧 Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check existing documentation in `MonitorAI_Presentation.md`

## 🔐 Security Notes

- Change default SECRET_KEY in production
- Use environment variables for sensitive data
- Deploy with proper WSGI server (Gunicorn, uWSGI)
- Enable HTTPS in production
- Implement rate limiting for API endpoints
- Sanitize all file uploads

## 🚀 Production Deployment

For production environments:
```bash
# Install production WSGI server
pip install gunicorn

# Run with Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app

# Consider using Nginx as reverse proxy
# Enable SSL/TLS certificates
# Set up proper logging and monitoring
```

## 📚 Further Reading

- [PyTorch Documentation](https://pytorch.org/docs/)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [Librosa Audio Analysis](https://librosa.org/)
- See `MonitorAI_Presentation.md` for detailed project report

---

**Last Updated**: June 2026  
**Status**: Active Development
#   C N N _ A u d i o _ P r o j e c t  
 