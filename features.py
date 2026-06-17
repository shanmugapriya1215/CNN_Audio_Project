import numpy as np
from collections import deque

# ── Fault Type Multi-class Labels ─────────────────────────────────────────────
AUDIO_FAULT_TYPES = {
    0: 'Normal Operation',
    1: 'Bearing Fault',
    2: 'Imbalance',
    3: 'Misalignment',
    4: 'Cavitation',
    5: 'Looseness',
}

SERVER_FAULT_TYPES = {
    'cpu_spike':   'CPU Spike Overload',
    'thermal':     'Thermal Runaway',
    'power_surge': 'Power Surge',
    'cache_fault': 'Cache Subsystem Fault',
    'combined':    'Multi-factor Anomaly',
    'normal':      'Normal Operation',
}

def identify_server_fault(metrics: dict) -> str:
    cpu   = metrics.get('cpu_usage', 0)
    temp  = metrics.get('cpu_temp', 0)
    power = metrics.get('power_consumption', 0)
    cache = metrics.get('cache_miss_rate', 0)

    if temp > 85 and cpu > 80:
        return SERVER_FAULT_TYPES['thermal']
    if power > 250:
        return SERVER_FAULT_TYPES['power_surge']
    if cpu > 90 and temp < 75:
        return SERVER_FAULT_TYPES['cpu_spike']
    if cache > 20:
        return SERVER_FAULT_TYPES['cache_fault']
    if cpu > 70 and temp > 70 and power > 180:
        return SERVER_FAULT_TYPES['combined']
    return SERVER_FAULT_TYPES['normal']

# ── System Health Score (0–100) ───────────────────────────────────────────────
def compute_health_score(metrics: dict, prediction_label: str, confidence: float) -> float:
    cpu   = metrics.get('cpu_usage', 0)
    temp  = metrics.get('cpu_temp', 0)
    clock = metrics.get('clock_speed', 2.5)
    cache = metrics.get('cache_miss_rate', 5)
    power = metrics.get('power_consumption', 100)

    # Individual component scores (100 = perfect)
    cpu_score   = max(0, 100 - cpu)                          # lower cpu = better
    temp_score  = max(0, 100 - ((temp - 35) / 70 * 100))    # 35°C ideal, 105°C worst
    cache_score = max(0, 100 - (cache / 30 * 100))           # 0% ideal, 30% worst
    power_score = max(0, 100 - ((power - 50) / 300 * 100))  # 50W ideal, 350W worst
    clock_score = min(100, (clock / 4.5) * 100)              # normalized clock

    base = (cpu_score * 0.30 + temp_score * 0.25 +
            cache_score * 0.20 + power_score * 0.15 + clock_score * 0.10)

    # Penalty if model detects anomaly
    if 'ANOMALY' in prediction_label or 'FAULTY' in prediction_label:
        penalty = (confidence / 100) * 30
        base    = max(0, base - penalty)

    return round(min(100, max(0, base)), 1)

def compute_audio_health(prediction_label: str, confidence: float) -> float:
    if 'NORMAL' in prediction_label:
        return round(min(100, 60 + (confidence / 100) * 40), 1)
    else:
        return round(max(0, 60 - (confidence / 100) * 60), 1)

# ── Forecasting (trend-based next-N-step prediction) ─────────────────────────
class AnomalyForecaster:
    def __init__(self, window=20):
        self.scores   = deque(maxlen=window)
        self.labels   = deque(maxlen=window)

    def add(self, health_score: float, is_anomaly: bool):
        self.scores.append(health_score)
        self.labels.append(1 if is_anomaly else 0)

    def forecast(self, steps=5) -> dict:
        if len(self.scores) < 5:
            return {'available': False, 'message': 'Collecting data... need 5+ readings'}

        arr   = np.array(list(self.scores))
        trend = float(np.polyfit(range(len(arr)), arr, 1)[0])   # slope per step

        # Avoid endless strong tail-spiral downward prediction by capping slope and smoothing
        if trend < 0:
            trend *= 0.3  # Reduce negative slope by 70%
            trend = max(trend, -0.2)  # max downward drift rate per step

        # If last score is already low, floor the projected descent to avoid 0 avalanche
        last = arr[-1]
        if last < 20 and trend < 0:
            trend = max(trend, -0.05)

        projected = []
        last      = arr[-1]
        for i in range(1, steps + 1):
            val = max(0, min(100, last + trend * i))
            projected.append(round(val, 1))

        anomaly_rate = sum(list(self.labels)) / len(self.labels)
        risk_trend   = 'WORSENING' if trend < -0.5 else 'IMPROVING' if trend > 0.5 else 'STABLE'

        final_score = projected[-1]
        if final_score < 40:
            forecast_risk = 'HIGH RISK'
        elif final_score < 65:
            forecast_risk = 'MEDIUM RISK'
        else:
            forecast_risk = 'LOW RISK'

        return {
            'available':     True,
            'trend':         risk_trend,
            'slope_per_min': round(trend, 3),
            'projected':     projected,
            'forecast_risk': forecast_risk,
            'anomaly_rate':  round(anomaly_rate * 100, 1),
            'message':       f"System trending {risk_trend} — forecast: {forecast_risk} in next {steps} readings"
        }

# Singleton forecaster shared across requests
forecaster = AnomalyForecaster(window=30)

# ── SHAP-style Feature Importance (lightweight, no shap library needed) ───────
FEATURE_NAMES = ['CPU Usage', 'CPU Temp', 'Clock Speed', 'Cache Miss', 'Power']
FEATURE_THRESHOLDS = {
    'cpu_usage':         {'warn': 70, 'crit': 85,  'unit': '%',  'idx': 0},
    'cpu_temp':          {'warn': 70, 'crit': 85,  'unit': '°C', 'idx': 1},
    'clock_speed':       {'warn': 3.5,'crit': 4.2, 'unit': 'GHz','idx': 2},
    'cache_miss_rate':   {'warn': 10, 'crit': 20,  'unit': '%',  'idx': 3},
    'power_consumption': {'warn':160, 'crit': 250, 'unit': 'W',  'idx': 4},
}

def explain_anomaly(metrics: dict, confidence: float) -> list:
    explanations = []
    for key, th in FEATURE_THRESHOLDS.items():
        val = metrics.get(key, 0)
        if val >= th['crit']:
            sev   = 'HIGH'
            score = 1.0
        elif val >= th['warn']:
            sev   = 'MEDIUM'
            score = 0.5 + (val - th['warn']) / max(1, th['crit'] - th['warn']) * 0.5
        else:
            sev   = 'LOW'
            score = val / th['warn'] * 0.3 if th['warn'] else 0

        explanations.append({
            'feature':    FEATURE_NAMES[th['idx']],
            'value':      round(val, 2),
            'unit':       th['unit'],
            'severity':   sev,
            'impact':     round(score * confidence / 100 * 100, 1),
            'threshold':  th['crit'],
        })

    explanations.sort(key=lambda x: x['impact'], reverse=True)
    return explanations