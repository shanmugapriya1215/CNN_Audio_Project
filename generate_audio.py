import os
import numpy as np
import soundfile as sf

# ─────────────────────────────────────────────────────────────────────────────
# Audio Test Data Generation Script
# Generates 3 test audio files (Normal, Medium Risk, High Risk) at 22050Hz, 3sec
# ─────────────────────────────────────────────────────────────────────────────

# Configuration
SAMPLE_RATE = 22050
DURATION = 3.0
TOTAL_SAMPLES = int(SAMPLE_RATE * DURATION)
OUTPUT_DIR = 'audio_data/test_files'

# Create output directory if it doesn't exist
os.makedirs(OUTPUT_DIR, exist_ok=True)

print(f"[INFO] Generating test audio files in {OUTPUT_DIR}/")
print(f"[INFO] Sample Rate: {SAMPLE_RATE}Hz, Duration: {DURATION}s, Samples: {TOTAL_SAMPLES}")

# ─────────────────────────────────────────────────────────────────────────────
# 1. Normal Audio: Smooth base (50Hz) + low noise (Amplitude < 0.2)
# ─────────────────────────────────────────────────────────────────────────────
print("\n[GENERATING] test_normal.wav (Smooth 50Hz + low noise)...")
t = np.arange(TOTAL_SAMPLES) / SAMPLE_RATE
base_freq = 50
signal_normal = 0.15 * np.sin(2 * np.pi * base_freq * t)           # Base 50Hz, amplitude 0.15
noise_normal = 0.02 * np.random.randn(TOTAL_SAMPLES)                # Low noise (0.02)
audio_normal = signal_normal + noise_normal
audio_normal = np.clip(audio_normal, -1.0, 1.0)  # Clip to [-1, 1]
sf.write(os.path.join(OUTPUT_DIR, 'test_normal.wav'), audio_normal, SAMPLE_RATE)
print(f"  ✓ Saved: {OUTPUT_DIR}/test_normal.wav (Amplitude: {np.max(np.abs(audio_normal)):.3f})")

# ─────────────────────────────────────────────────────────────────────────────
# 2. Medium Risk: Base freq + modulation + minor clicks (Amplitude 0.4-0.6)
# ─────────────────────────────────────────────────────────────────────────────
print("\n[GENERATING] test_medium_risk.wav (Modulated 50Hz + clicks)...")
base_freq = 50
modulation_freq = 5
# Amplitude modulation: slight wobble
modulation = 1 + 0.3 * np.sin(2 * np.pi * modulation_freq * t)
signal_medium = 0.35 * modulation * np.sin(2 * np.pi * base_freq * t)

# Add minor clicks (spike noise)
clicks = np.zeros(TOTAL_SAMPLES)
click_positions = np.random.choice(TOTAL_SAMPLES, size=int(TOTAL_SAMPLES * 0.05), replace=False)  # 5% clips
clicks[click_positions] = np.random.choice([-1, 1], size=len(click_positions)) * np.random.uniform(0.15, 0.25, len(click_positions))

noise_medium = 0.05 * np.random.randn(TOTAL_SAMPLES)
audio_medium = signal_medium + clicks + noise_medium
audio_medium = np.clip(audio_medium, -1.0, 1.0)
sf.write(os.path.join(OUTPUT_DIR, 'test_medium_risk.wav'), audio_medium, SAMPLE_RATE)
print(f"  ✓ Saved: {OUTPUT_DIR}/test_medium_risk.wav (Amplitude: {np.max(np.abs(audio_medium)):.3f})")

# ─────────────────────────────────────────────────────────────────────────────
# 3. High Risk: Heavy modulation + loud clicks + high noise (Amplitude > 0.8)
# ─────────────────────────────────────────────────────────────────────────────
print("\n[GENERATING] test_high_risk.wav (Heavy modulation + loud noise)...")
base_freq = 50
modulation_freq = 3
# Aggressive amplitude modulation
modulation = 1 + 0.8 * np.sin(2 * np.pi * modulation_freq * t)
signal_high = 0.45 * modulation * np.sin(2 * np.pi * base_freq * t)

# Add loud clicks (spike noise)
clicks = np.zeros(TOTAL_SAMPLES)
click_positions = np.random.choice(TOTAL_SAMPLES, size=int(TOTAL_SAMPLES * 0.15), replace=False)  # 15% clicks
clicks[click_positions] = np.random.choice([-1, 1], size=len(click_positions)) * np.random.uniform(0.35, 0.55, len(click_positions))

# High background noise
noise_high = 0.15 * np.random.randn(TOTAL_SAMPLES)
audio_high = signal_high + clicks + noise_high
audio_high = np.clip(audio_high, -1.0, 1.0)
sf.write(os.path.join(OUTPUT_DIR, 'test_high_risk.wav'), audio_high, SAMPLE_RATE)
print(f"  ✓ Saved: {OUTPUT_DIR}/test_high_risk.wav (Amplitude: {np.max(np.abs(audio_high)):.3f})")

print("\n" + "="*80)
print("[SUCCESS] All audio test files generated successfully!")
print(f"Location: {os.path.abspath(OUTPUT_DIR)}")
print("Files:")
print(f"  - test_normal.wav        (Smooth, low noise)")
print(f"  - test_medium_risk.wav   (Modulated, minor clicks)")
print(f"  - test_high_risk.wav     (Heavy modulation, loud noise)")
print("="*80)