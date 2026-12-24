"""
Windowed Feature Extraction for Real-Time Side-Channel Anomaly Detection.

Extracts hardware-friendly features per AES-128 operation window:
- vdd_mean, vdd_var, vdd_min, vdd_max, vdd_max_slope
- idd_mean, idd_var, idd_peak, idd_max_slope
- clk_max, clk_min
- cycle_count
- request_rate_hz
"""

from typing import List, Tuple
import numpy as np
from sim.trace_generator import TraceWindow

FEATURE_NAMES = [
    "vdd_mean",
    "vdd_var",
    "vdd_min",
    "vdd_max",
    "vdd_max_slope",
    "idd_mean",
    "idd_var",
    "idd_peak",
    "idd_max_slope",
    "clk_max",
    "clk_min",
    "cycle_count",
    "request_rate_hz",
]


def extract_features(w: TraceWindow) -> np.ndarray:
    """Extract a 13-element feature vector from a TraceWindow."""
    vdd_slope = np.max(np.abs(np.diff(w.vdd)))
    idd_slope = np.max(np.abs(np.diff(w.idd)))
    return np.array([
        float(np.mean(w.vdd)),
        float(np.var(w.vdd)),
        float(np.min(w.vdd)),
        float(np.max(w.vdd)),
        float(vdd_slope),
        float(np.mean(w.idd)),
        float(np.var(w.idd)),
        float(np.max(w.idd)),
        float(idd_slope),
        float(np.max(w.clk_freq_mhz)),
        float(np.min(w.clk_freq_mhz)),
        float(w.cycle_count),
        float(w.request_rate_hz),
    ], dtype=np.float64)


def extract_dataset_features(windows: List[TraceWindow]) -> Tuple[np.ndarray, np.ndarray]:
    """Return (X, y_labels) for a list of TraceWindows."""
    X = np.vstack([extract_features(w) for w in windows])
    y = np.array([w.label for w in windows])
    return X, y
