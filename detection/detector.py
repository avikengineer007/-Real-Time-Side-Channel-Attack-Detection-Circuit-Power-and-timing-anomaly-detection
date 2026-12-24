"""
Two-Tier Side-Channel Attack Detector.

Tier 1: Deterministic hardware-friendly thresholds for fast glitches and timing violations.
Tier 2: Lightweight statistical / TinyML (LogisticRegression on standardized features)
        for subtle anomalies (power-path tampering, trace-collection bursts).
"""

from dataclasses import dataclass
from typing import Tuple
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from sim.features import FEATURE_NAMES, extract_features
from sim.trace_generator import (
    CYCLE_TOLERANCE,
    FS_HZ,
    NOMINAL_CYCLES,
    TraceWindow,
    WINDOW_SAMPLES,
)

# Feature indices
IDX_VDD_MIN = FEATURE_NAMES.index("vdd_min")
IDX_VDD_MAX = FEATURE_NAMES.index("vdd_max")
IDX_VDD_SLOPE = FEATURE_NAMES.index("vdd_max_slope")
IDX_CLK_MAX = FEATURE_NAMES.index("clk_max")
IDX_CLK_MIN = FEATURE_NAMES.index("clk_min")
IDX_CYCLES = FEATURE_NAMES.index("cycle_count")
IDX_REQ_RATE = FEATURE_NAMES.index("request_rate_hz")


@dataclass
class DetectionResult:
    is_attack: bool
    tier: int               # 0 = none, 1 = deterministic, 2 = TinyML/statistical
    reason: str
    action: str             # NONE, RATE_LIMIT, HALT_CRYPTO, ZEROIZE_KEY
    latency_us: float       # Simulated detection latency in microseconds
    score: float            # Tier 2 probability score


class TwoTierDetector:
    """Two-tier anomaly detector for AES-128 power/timing monitoring."""

    def __init__(self, tier2_threshold: float = 0.5):
        self.tier2_threshold = tier2_threshold
        self.scaler = StandardScaler()
        self.clf = LogisticRegression(max_iter=500, random_state=42)
        self.is_fitted = False

    def fit(self, X_train: np.ndarray, y_train_labels: np.ndarray) -> None:
        """Train Tier 2 model on binary (normal vs attack) labels from training session."""
        y_bin = (y_train_labels != "normal").astype(int)
        X_scaled = self.scaler.fit_transform(X_train)
        self.clf.fit(X_scaled, y_bin)
        self.is_fitted = True

    def _check_tier1(self, feat: np.ndarray) -> Tuple[bool, str, str, float]:
        """Deterministic threshold checks. Returns (triggered, reason, action, latency_us)."""
        sample_us = 1e6 / FS_HZ  # 0.5 us per sample at 2 MSPS

        if feat[IDX_VDD_MIN] < 2.95 or feat[IDX_VDD_MAX] > 3.65 or feat[IDX_VDD_SLOPE] > 0.35:
            return True, "voltage_glitch_threshold", "ZEROIZE_KEY", sample_us

        if feat[IDX_CLK_MAX] > 55.0 or feat[IDX_CLK_MIN] < 41.0:
            return True, "clock_glitch_threshold", "ZEROIZE_KEY", sample_us

        if abs(feat[IDX_CYCLES] - NOMINAL_CYCLES) > CYCLE_TOLERANCE:
            # End of AES operation (~110 cycles @ 48 MHz = 2.29 us)
            return True, "timing_violation_threshold", "HALT_CRYPTO", 2.3

        return False, "normal", "NONE", 0.0

    def predict_window(self, w: TraceWindow) -> DetectionResult:
        """Run Tier 1 then Tier 2 detection on a single TraceWindow."""
        feat = extract_features(w)
        t1_hit, reason, action, lat_us = self._check_tier1(feat)

        if self.is_fitted:
            X_scaled = self.scaler.transform(feat.reshape(1, -1))
            prob = float(self.clf.predict_proba(X_scaled)[0, 1])
        else:
            prob = 0.0

        if t1_hit:
            return DetectionResult(
                is_attack=True,
                tier=1,
                reason=reason,
                action=action,
                latency_us=lat_us,
                score=max(prob, 1.0),
            )

        if self.is_fitted and prob >= self.tier2_threshold:
            window_us = (WINDOW_SAMPLES / FS_HZ) * 1e6 + 2.0  # Window + ~2us inference
            action = "RATE_LIMIT" if feat[IDX_REQ_RATE] > 200.0 else "HALT_CRYPTO"
            return DetectionResult(
                is_attack=True,
                tier=2,
                reason="tier2_statistical_anomaly",
                action=action,
                latency_us=window_us,
                score=prob,
            )

        return DetectionResult(
            is_attack=False,
            tier=0,
            reason="normal",
            action="NONE",
            latency_us=0.0,
            score=prob,
        )
