"""
test_audio.py — Standalone audio model evaluation tool.
Usage:
  python test_audio.py path/to/audio.wav
  python test_audio.py --folder audio_data/test_files
  python test_audio.py --eval          (run full evaluation on all test sets)
"""
import sys, os
import numpy as np
import torch
import torch.nn as nn
import librosa

SR, DUR, N_MELS = 22050, 3, 64
TARGET = SR * DUR

class AudioCNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.conv1 = nn.Conv2d(1, 16, kernel_size=3, padding=1)
        self.bn1   = nn.BatchNorm2d(16)
        self.conv2 = nn.Conv2d(16, 32, kernel_size=3, padding=1)
        self.bn2   = nn.BatchNorm2d(32)
        self.pool  = nn.MaxPool2d(2, 2)
        self.relu  = nn.ReLU()
        self.drop  = nn.Dropout(0.5)
        self.fc1   = nn.Linear(32 * 16 * 32, 64)
        self.fc2   = nn.Linear(64, 2)

    def forward(self, x):
        x = self.pool(self.relu(self.bn1(self.conv1(x))))
        x = self.pool(self.relu(self.bn2(self.conv2(x))))
        x = x.view(x.size(0), -1)
        x = self.drop(self.relu(self.fc1(x)))
        return self.fc2(x)

def load_model():
    model = AudioCNN()
    model.load_state_dict(torch.load('models/audio_model.pt', map_location='cpu'))
    model.eval()
    mean = float(np.load('models/mean.npy'))
    std  = float(np.load('models/std.npy'))
    return model, mean, std

def extract_mel(filepath, mean, std):
    y, sr = librosa.load(filepath, sr=SR, duration=DUR)
    y = np.pad(y, (0, max(0, TARGET - len(y))))[:TARGET]
    mel = librosa.feature.melspectrogram(y=y, sr=sr, n_mels=N_MELS)
    mel = librosa.power_to_db(mel, ref=np.max)
    return (mel - mean) / (std + 1e-8)

def predict_file(filepath, model, mean, std):
    mel    = extract_mel(filepath, mean, std)
    tensor = torch.FloatTensor(mel).unsqueeze(0).unsqueeze(0)
    with torch.no_grad():
        out   = model(tensor)
        probs = torch.softmax(out / 2.5, dim=1)
        pred  = torch.argmax(probs, dim=1).item()
        conf  = probs[0][pred].item() * 100
    label = 'FAULTY SOUND' if pred == 1 else 'NORMAL SOUND'
    risk  = 'HIGH RISK' if (pred == 1 and conf >= 85) else \
            'MEDIUM RISK' if pred == 1 else 'NORMAL'
    return pred, label, conf, risk

def print_result(filepath, label, conf, risk):
    sep = '─' * 50
    print(f"\n{sep}")
    print(f"  File      : {os.path.basename(filepath)}")
    print(f"  Prediction: {label}")
    print(f"  Confidence: {conf:.2f}%")
    print(f"  Risk Level: {risk}")
    print(sep)

def test_single(filepath):
    if not os.path.exists(filepath):
        print(f"File not found: {filepath}"); return
    model, mean, std = load_model()
    _, label, conf, risk = predict_file(filepath, model, mean, std)
    print_result(filepath, label, conf, risk)

def test_folder(folder):
    if not os.path.isdir(folder):
        print(f"Folder not found: {folder}"); return
    files = sorted([f for f in os.listdir(folder) if f.endswith('.wav')])
    if not files:
        print(f"No .wav files in {folder}"); return
    model, mean, std = load_model()
    correct = total = 0
    print(f"\n{'─'*60}")
    print(f"  Testing {len(files)} files in {folder}")
    print(f"{'─'*60}")
    for f in files:
        path = os.path.join(folder, f)
        pred, label, conf, risk = predict_file(path, model, mean, std)
        expected_faulty = 'faulty' in f.lower()
        is_correct = (pred == 1) == expected_faulty
        correct += int(is_correct)
        total   += 1
        tick = '✓' if is_correct else '✗'
        print(f"  {tick} {f:<35} {label:<15} {conf:5.1f}%  {risk}")
    print(f"{'─'*60}")
    print(f"  Accuracy: {correct}/{total} ({correct/total*100:.1f}%)")

def full_eval():
    test_dirs = [
        ('audio_data/test_files',   'Mixed test set'),
        ('audio_data/normal',       'Normal eval set'),
        ('audio_data/faulty',       'Faulty eval set'),
    ]
    for folder, label in test_dirs:
        if os.path.isdir(folder) and os.listdir(folder):
            print(f"\n{'='*60}")
            print(f"  {label}: {folder}")
            test_folder(folder)

if __name__ == '__main__':
    args = sys.argv[1:]
    if not args:
        print(__doc__); sys.exit(0)
    if args[0] == '--eval':
        full_eval()
    elif args[0] == '--folder':
        folder = args[1] if len(args) > 1 else 'audio_data/test_files'
        test_folder(folder)
    elif args[0].endswith('.wav'):
        test_single(args[0])
    else:
        print(f"Unknown argument: {args[0]}")
        print(__doc__)