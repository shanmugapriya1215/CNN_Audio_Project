import os
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
import librosa

SR      = 22050
DUR     = 3
TARGET  = SR * DUR
N_MELS  = 64

# ─── Model ─────────────────────────────────────────────────────────────────────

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

# ─── Feature Extraction ────────────────────────────────────────────────────────

def extract_mel(filepath):
    y, sr = librosa.load(filepath, sr=SR, duration=DUR)
    y = np.pad(y, (0, max(0, TARGET - len(y))))[:TARGET]
    mel = librosa.feature.melspectrogram(y=y, sr=sr, n_mels=N_MELS)
    return librosa.power_to_db(mel, ref=np.max)

# ─── Dataset ───────────────────────────────────────────────────────────────────

class AudioDataset(Dataset):
    def __init__(self, paths, labels, mean, std):
        self.paths  = paths
        self.labels = labels
        self.mean   = mean
        self.std    = std

    def __len__(self):
        return len(self.paths)

    def __getitem__(self, idx):
        mel = extract_mel(self.paths[idx])
        mel = (mel - self.mean) / (self.std + 1e-8)
        return (torch.FloatTensor(mel).unsqueeze(0),
                torch.tensor(self.labels[idx], dtype=torch.long))

# ─── Utilities ─────────────────────────────────────────────────────────────────

def collect_files(folder, label):
    paths, labels = [], []
    if os.path.isdir(folder):
        for f in sorted(os.listdir(folder)):
            if f.lower().endswith('.wav'):
                paths.append(os.path.join(folder, f))
                labels.append(label)
    return paths, labels

# ─── Training ──────────────────────────────────────────────────────────────────

def train():
    os.makedirs('models', exist_ok=True)

    # Prefer dedicated train folders; fallback to normal/faulty
    n_paths, n_labels = collect_files('audio_data/train_normal', 0)
    f_paths, f_labels = collect_files('audio_data/train_faulty', 1)
    if not n_paths:
        n_paths, n_labels = collect_files('audio_data/normal', 0)
    if not f_paths:
        f_paths, f_labels = collect_files('audio_data/faulty', 1)

    all_paths  = n_paths + f_paths
    all_labels = n_labels + f_labels

    if not all_paths:
        print("No .wav files found. Run generate_audio.py first.")
        return

    print(f"Found {len(all_paths)} audio files ({len(n_paths)} normal, {len(f_paths)} faulty)")
    print("Extracting mel spectrograms...")
    mels = np.stack([extract_mel(p) for p in all_paths])
    mean = float(mels.mean())
    std  = float(mels.std())
    np.save('models/mean.npy', mean)
    np.save('models/std.npy',  std)
    print(f"Normalization — mean: {mean:.4f}, std: {std:.4f}")

    # Train/val split
    idx   = np.random.permutation(len(all_paths))
    split = max(1, int(0.8 * len(idx)))
    tr, vl = idx[:split], idx[split:]

    def pick(i): return ([all_paths[j] for j in i], [all_labels[j] for j in i])
    tr_paths, tr_labels = pick(tr)
    vl_paths, vl_labels = pick(vl)

    tr_ds = AudioDataset(tr_paths, tr_labels, mean, std)
    vl_ds = AudioDataset(vl_paths, vl_labels, mean, std)
    tr_dl = DataLoader(tr_ds, batch_size=4, shuffle=True,  num_workers=0)
    vl_dl = DataLoader(vl_ds, batch_size=4, shuffle=False, num_workers=0)

    model = AudioCNN()
    opt   = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    crit  = nn.CrossEntropyLoss()
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=20)

    best_acc = 0.0
    for epoch in range(1, 21):
        model.train()
        tr_loss = tr_cor = tr_tot = 0
        for x, y in tr_dl:
            opt.zero_grad()
            out  = model(x)
            loss = crit(out, y)
            loss.backward()
            opt.step()
            tr_loss += loss.item()
            tr_cor  += (out.argmax(1) == y).sum().item()
            tr_tot  += y.size(0)
        sched.step()

        model.eval()
        vl_cor = vl_tot = 0
        with torch.no_grad():
            for x, y in vl_dl:
                out     = model(x)
                vl_cor += (out.argmax(1) == y).sum().item()
                vl_tot += y.size(0)

        tr_acc = tr_cor / tr_tot * 100 if tr_tot else 0
        vl_acc = vl_cor / vl_tot * 100 if vl_tot else 100  # perfect if no val set

        print(f"Epoch {epoch:02d}/20 | Loss: {tr_loss/len(tr_dl):.4f} "
              f"| Train: {tr_acc:.1f}% | Val: {vl_acc:.1f}%")

        if vl_acc >= best_acc:
            best_acc = vl_acc
            torch.save(model.state_dict(), 'models/audio_model.pt')

    print(f"\n[DONE] Best val accuracy: {best_acc:.1f}%")
    print("Model saved → models/audio_model.pt")

if __name__ == '__main__':
    train()