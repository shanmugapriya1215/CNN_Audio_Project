import os
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

# ─────────────────────────────────────────────────────────────────────────────
# Server Log Test Data Generation Script
# Generates 3 test CSV files with server metrics (200 rows each)
# ─────────────────────────────────────────────────────────────────────────────

# Configuration
NUM_ROWS = 200
OUTPUT_DIR = 'server_data'

# Create output directory if it doesn't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)

print(f"[INFO] Generating test server log files in {OUTPUT_DIR}/")
print(f"[INFO] Rows per file: {NUM_ROWS}")

# ─────────────────────────────────────────────────────────────────────────────
# Helper function to generate timestamps
# ─────────────────────────────────────────────────────────────────────────────
def generate_timestamps(n_rows, start_minutes_ago=0):
    """Generate equally-spaced timestamps (1-minute intervals)"""
    end_time = datetime.now() - timedelta(minutes=start_minutes_ago)
    start_time = end_time - timedelta(minutes=n_rows)
    timestamps = [start_time + timedelta(minutes=i) for i in range(n_rows)]
    return [ts.strftime('%Y-%m-%d %H:%M:%S') for ts in timestamps]

# ─────────────────────────────────────────────────────────────────────────────
# 1. Normal: CPU (10-40%), Temp (35-50°C), Clock (2.0-2.5 GHz), Cache (0-5%), Power (50-100W)
# ─────────────────────────────────────────────────────────────────────────────
print("\n[GENERATING] test_normal.csv (Normal system operation)...")
rng = np.random.default_rng(seed=42)
df_normal = pd.DataFrame({
    'Timestamp': generate_timestamps(NUM_ROWS, start_minutes_ago=1000),
    'CPU Usage (%)': np.round(rng.uniform(10, 40, NUM_ROWS), 2),
    'CPU Temperature (°C)': np.round(rng.uniform(35, 50, NUM_ROWS), 2),
    'Clock Speed (GHz)': np.round(rng.uniform(2.0, 2.5, NUM_ROWS), 3),
    'Cache Miss Rate (%)': np.round(rng.uniform(0, 5, NUM_ROWS), 2),
    'Power Consumption (W)': np.round(rng.uniform(50, 100, NUM_ROWS), 2),
})
df_normal.to_csv(os.path.join(OUTPUT_DIR, 'test_normal.csv'), index=False)
print(f"  ✓ Saved: {OUTPUT_DIR}/test_normal.csv")
print(f"    CPU: {df_normal['CPU Usage (%)'].min():.1f}% - {df_normal['CPU Usage (%)'].max():.1f}%")
print(f"    Temp: {df_normal['CPU Temperature (°C)'].min():.1f}°C - {df_normal['CPU Temperature (°C)'].max():.1f}°C")
print(f"    Power: {df_normal['Power Consumption (W)'].min():.1f}W - {df_normal['Power Consumption (W)'].max():.1f}W")

# ─────────────────────────────────────────────────────────────────────────────
# 2. Medium Risk: CPU (65-80%), Temp (65-75°C), Clock (3.2-3.8 GHz), Cache (8-15%), Power (130-160W)
# ─────────────────────────────────────────────────────────────────────────────
print("\n[GENERATING] test_medium_risk.csv (Elevated system metrics)...")
rng = np.random.default_rng(seed=43)
df_medium = pd.DataFrame({
    'Timestamp': generate_timestamps(NUM_ROWS, start_minutes_ago=500),
    'CPU Usage (%)': np.round(rng.uniform(65, 80, NUM_ROWS), 2),
    'CPU Temperature (°C)': np.round(rng.uniform(65, 75, NUM_ROWS), 2),
    'Clock Speed (GHz)': np.round(rng.uniform(3.2, 3.8, NUM_ROWS), 3),
    'Cache Miss Rate (%)': np.round(rng.uniform(8, 15, NUM_ROWS), 2),
    'Power Consumption (W)': np.round(rng.uniform(130, 160, NUM_ROWS), 2),
})
df_medium.to_csv(os.path.join(OUTPUT_DIR, 'test_medium_risk.csv'), index=False)
print(f"  ✓ Saved: {OUTPUT_DIR}/test_medium_risk.csv")
print(f"    CPU: {df_medium['CPU Usage (%)'].min():.1f}% - {df_medium['CPU Usage (%)'].max():.1f}%")
print(f"    Temp: {df_medium['CPU Temperature (°C)'].min():.1f}°C - {df_medium['CPU Temperature (°C)'].max():.1f}°C")
print(f"    Power: {df_medium['Power Consumption (W)'].min():.1f}W - {df_medium['Power Consumption (W)'].max():.1f}W")

# ─────────────────────────────────────────────────────────────────────────────
# 3. High Risk: CPU (90-100%), Temp (85-100°C), Clock (3.8-4.5 GHz), Cache (18-28%), Power (220-300W)
# ─────────────────────────────────────────────────────────────────────────────
print("\n[GENERATING] test_high_risk.csv (Critical system metrics)...")
rng = np.random.default_rng(seed=44)
df_high = pd.DataFrame({
    'Timestamp': generate_timestamps(NUM_ROWS, start_minutes_ago=0),
    'CPU Usage (%)': np.round(rng.uniform(90, 100, NUM_ROWS), 2),
    'CPU Temperature (°C)': np.round(rng.uniform(85, 100, NUM_ROWS), 2),
    'Clock Speed (GHz)': np.round(rng.uniform(3.8, 4.5, NUM_ROWS), 3),
    'Cache Miss Rate (%)': np.round(rng.uniform(18, 28, NUM_ROWS), 2),
    'Power Consumption (W)': np.round(rng.uniform(220, 300, NUM_ROWS), 2),
})
df_high.to_csv(os.path.join(OUTPUT_DIR, 'test_high_risk.csv'), index=False)
print(f"  ✓ Saved: {OUTPUT_DIR}/test_high_risk.csv")
print(f"    CPU: {df_high['CPU Usage (%)'].min():.1f}% - {df_high['CPU Usage (%)'].max():.1f}%")
print(f"    Temp: {df_high['CPU Temperature (°C)'].min():.1f}°C - {df_high['CPU Temperature (°C)'].max():.1f}°C")
print(f"    Power: {df_high['Power Consumption (W)'].min():.1f}W - {df_high['Power Consumption (W)'].max():.1f}W")

print("\n" + "="*80)
print("[SUCCESS] All test server log files generated successfully!")
print(f"Location: {os.path.abspath(OUTPUT_DIR)}")
print("Files:")
print(f"  - test_normal.csv       (Normal operation: Low CPU, temp, power)")
print(f"  - test_medium_risk.csv  (Elevated metrics: Medium CPU, temp, power)")
print(f"  - test_high_risk.csv    (Critical metrics: High CPU, temp, power)")
print("="*80)