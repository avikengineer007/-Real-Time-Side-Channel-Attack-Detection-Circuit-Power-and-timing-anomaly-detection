"""
Evaluation script for the Two-Tier Side-Channel Attack Detector.

Keeps training and test sessions strictly separate (different seeds).
Reports detection rate per attack type, false positive rate, and detection latency.
All results are labeled SIMULATED.
"""

import json
from collections import defaultdict
import numpy as np

from sim.trace_generator import generate_dataset
from sim.features import extract_dataset_features
from detection.detector import TwoTierDetector


def evaluate() -> dict:
    train_windows = generate_dataset(n_normal=1000, n_per_attack=200, seed=42)
    test_windows = generate_dataset(n_normal=500, n_per_attack=100, seed=999)

    X_train, y_train = extract_dataset_features(train_windows)
    detector = TwoTierDetector(tier2_threshold=0.5)
    detector.fit(X_train, y_train)

    by_class = defaultdict(list)
    latencies = defaultdict(list)

    for w in test_windows:
        res = detector.predict_window(w)
        by_class[w.label].append(res.is_attack)
        if res.is_attack and w.label != "normal":
            latencies[w.label].append(res.latency_us)

    normal_preds = by_class["normal"]
    fpr = float(np.mean(normal_preds))

    attack_metrics = {}
    for cls, preds in sorted(by_class.items()):
        if cls == "normal":
            continue
        det_rate = float(np.mean(preds))
        mean_lat = float(np.mean(latencies[cls])) if latencies[cls] else None
        attack_metrics[cls] = {
            "detection_rate": round(det_rate, 4),
            "mean_latency_us": round(mean_lat, 2) if mean_lat is not None else None,
            "samples": len(preds),
        }

    report = {
        "status": "SIMULATED",
        "train_samples": len(train_windows),
        "test_samples": len(test_windows),
        "false_positive_rate": round(fpr, 4),
        "attack_metrics": attack_metrics,
    }
    return report


if __name__ == "__main__":
    rep = evaluate()
    print(json.dumps(rep, indent=2))
