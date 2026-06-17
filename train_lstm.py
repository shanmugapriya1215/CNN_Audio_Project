import os
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader

FEATURES = ['cpu_usage', 'cpu_temp', 'clock_speed', 'cache_miss_rate', 'power_consumption']
SEQ_LEN  = 10

# ─── Model ─────────────────────────────────────────────────────────────────────

class ServerLSTM(nn.Module):
    def __init__(self):
        super().__init__()
        self.lstm = nn.LSTM(input_size=5, hidden_size=64, num_layers=2,
                            batch_first=True, dropout=0.3)
        self.fc1  = nn.Linear(64, 32)
        self.fc2  = nn.Linear(32, 1)
        self.relu = nn.ReLU()

    def forward(self, x):
        out, _ = self.lstm(x)
        return self.fc2(self.relu(self.fc1(out[:, -1, :])))

# ─── Dataset ───────────────────────────────────────────────────────────────────

class ServerDataset(Dataset):
    def __init__(self, X, y):
        self.X = torch.FloatTensor(X)
        self.y = torch.FloatTensor(y).unsqueeze(1)

    def __len__(self):  return len(self.X)
    def __getitem__(self, i): return self.X[i], self.y[i]

def make_sequences(arr, label):
    seqs, labs = [], []
    for i in range(len(arr) - SEQ_LEN + 1):
        seqs.append(arr[i:i + SEQ_LEN])
        labs.append(label)
    return seqs, labs

# ─── Training ──────────────────────────────────────────────────────────────────

def normalize_feature_columns(df):
    mapping = {
        'cpu usage (%)': 'cpu_usage',
        'cpu temperature (°c)': 'cpu_temp',
        'clock speed (ghz)': 'clock_speed',
        'cache miss rate (%)': 'cache_miss_rate',
        'power consumption (w)': 'power_consumption',
        'timestamp': None,
    }
    columns = {c.strip().lower(): c for c in df.columns}
    rename_map = {}
    for alt, canon in mapping.items():
        if alt in columns and canon:
            rename_map[columns[alt]] = canon
    df = df.rename(columns=rename_map)
    if set(FEATURES).issubset(df.columns):
        return df[FEATURES]
    raise ValueError(f"Dataframe missing required features after normalization: {set(FEATURES) - set(df.columns)}")


def train():
    os.makedirs('models', exist_ok=True)

    normal_df  = normalize_feature_columns(pd.read_csv('server_data/normal.csv'))
    anomaly_df = normalize_feature_columns(pd.read_csv('server_data/anomaly.csv'))
    print(f"Loaded {len(normal_df)} normal rows and {len(anomaly_df)} anomaly rows.")

    # Compute normalization stats from combined training data
    combined = pd.concat([normal_df, anomaly_df])
    mean = combined.mean().values.astype(np.float32)
    std  = combined.std().values.astype(np.float32)
    std[std == 0] = 1.0
    np.save('models/mean_lstm.npy', mean)
    np.save('models/std_lstm.npy',  std)
    print(f"Saved normalization stats.")

    # Normalize
    def norm(df): return ((df.values - mean) / std).astype(np.float32)
    norm_arr = norm(normal_df)
    anom_arr = norm(anomaly_df)

    # Build sequences
    n_seqs, n_labs = make_sequences(norm_arr, 0)
    a_seqs, a_labs = make_sequences(anom_arr, 1)
    all_X = np.array(n_seqs + a_seqs)
    all_y = np.array(n_labs + a_labs, dtype=np.float32)
    print(f"Total sequences: {len(all_X)} ({len(n_seqs)} normal, {len(a_seqs)} anomaly)")

    # Shuffle and split 80/20
    idx   = np.random.permutation(len(all_X))
    split = int(0.8 * len(idx))
    tr_X, vl_X = all_X[idx[:split]], all_X[idx[split:]]
    tr_y, vl_y = all_y[idx[:split]], all_y[idx[split:]]

    tr_dl = DataLoader(ServerDataset(tr_X, tr_y), batch_size=16, shuffle=True)
    vl_dl = DataLoader(ServerDataset(vl_X, vl_y), batch_size=16, shuffle=False)

    model = ServerLSTM()
    opt   = torch.optim.Adam(model.parameters(), lr=1e-3)
    crit  = nn.BCEWithLogitsLoss()
    sched = torch.optim.lr_scheduler.StepLR(opt, step_size=7, gamma=0.5)

    best_acc = 0.0
    patience, no_improve = 10, 0  # larger patience for potentially noisy small datasets

    for epoch in range(1, 21):
        model.train()
        tr_loss = tr_cor = tr_tot = 0
        for x, y in tr_dl:
            opt.zero_grad()
            out  = model(x)
            loss = crit(out, y)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            tr_loss += loss.item()
            pred     = (torch.sigmoid(out) > 0.5).float()
            tr_cor  += (pred == y).sum().item()
            tr_tot  += y.size(0)
        sched.step()

        model.eval()
        vl_cor = vl_tot = 0
        with torch.no_grad():
            for x, y in vl_dl:
                pred    = (torch.sigmoid(model(x)) > 0.5).float()
                vl_cor += (pred == y).sum().item()
                vl_tot += y.size(0)

        tr_acc = tr_cor / tr_tot * 100
        vl_acc = vl_cor / vl_tot * 100 if vl_tot else 100
        print(f"Epoch {epoch:02d}/20 | Loss: {tr_loss/len(tr_dl):.4f} "
              f"| Train: {tr_acc:.1f}% | Val: {vl_acc:.1f}%")

        if vl_acc > best_acc:
            best_acc = vl_acc
            no_improve = 0
            torch.save(model.state_dict(), 'models/timeseries_lstm.pt')
        else:
            no_improve += 1
            if no_improve >= patience:
                print(f"Early stopping at epoch {epoch} (no improvement for {patience} epochs)")
                break

    print(f"\n[DONE] Best val accuracy: {best_acc:.1f}%")
    print("Model saved → models/timeseries_lstm.pt")

    # Evaluate on test sets
    evaluate_test_sets(mean, std)

def evaluate_test_sets(mean, std):
    model = ServerLSTM()
    model.load_state_dict(torch.load('models/timeseries_lstm.pt'))
    model.eval()

    test_files = [
        ('server_data/test_normal.csv',      0, 'Test Normal'),
        ('server_data/test_anomaly.csv',     1, 'Test Anomaly'),
        ('server_data/test_hard_normal.csv', 0, 'Hard Normal'),
        ('server_data/test_hard_anomaly.csv',1, 'Hard Anomaly'),
    ]

    alt_feature_map = {
        'cpu usage (%)': 'cpu_usage',
        'cpu temperature (°c)': 'cpu_temp',
        'clock speed (ghz)': 'clock_speed',
        'cache miss rate (%)': 'cache_miss_rate',
        'power consumption (w)': 'power_consumption',
        'timestamp': None,
    }

    def normalize_cols(df):
        cols = {c.strip().lower(): c for c in df.columns}
        rename = {}
        for alt_name, canonical in alt_feature_map.items():
            if alt_name in cols and canonical:
                rename[cols[alt_name]] = canonical
        return df.rename(columns=rename)

    print("\n─── Test Set Evaluation ──────────────────────────")
    for fpath, label, name in test_files:
        if not os.path.exists(fpath):
            continue

        df = pd.read_csv(fpath)
        if set(FEATURES).issubset(df.columns):
            df = df[FEATURES]
        else:
            df = normalize_cols(df)
            if set(FEATURES).issubset(df.columns):
                df = df[FEATURES]
            else:
                missing = set(FEATURES) - set(df.columns)
                print(f"WARNING: {name} file '{fpath}' missing columns: {sorted(missing)}; skipping")
                continue

        arr = ((df.values - mean) / std).astype(np.float32)
        seqs, labs = make_sequences(arr, label)
        if not seqs:
            print(f"WARNING: {name} file '{fpath}' has insufficient rows for sequence length {SEQ_LEN}")
            continue

        X = torch.FloatTensor(np.array(seqs))
        with torch.no_grad():
            preds = (torch.sigmoid(model(X) / 3.0) > 0.5).float().numpy().flatten()

        acc = (preds == label).mean() * 100
        print(f"  {name:<20} Accuracy: {acc:.1f}%")

if __name__ == '__main__':
    train()