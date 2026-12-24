"""
Automated unit tests for the Real-Time Side-Channel Attack Detection pipeline.
"""

import unittest
from sim.trace_generator import generate_dataset, ATTACK_GENERATORS
from sim.features import extract_dataset_features, FEATURE_NAMES
from detection.detector import TwoTierDetector


class TestSideChannelPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train_windows = generate_dataset(n_normal=200, n_per_attack=40, seed=42)
        cls.test_windows = generate_dataset(n_normal=100, n_per_attack=20, seed=999)
        X_train, y_train = extract_dataset_features(cls.train_windows)
        cls.detector = TwoTierDetector(tier2_threshold=0.5)
        cls.detector.fit(X_train, y_train)

    def test_feature_dimensions(self):
        X, y = extract_dataset_features(self.test_windows[:10])
        self.assertEqual(X.shape, (10, len(FEATURE_NAMES)))
        self.assertEqual(len(y), 10)

    def test_normal_low_fpr(self):
        normals = [w for w in self.test_windows if w.label == "normal"]
        fps = sum(1 for w in normals if self.detector.predict_window(w).is_attack)
        self.assertLessEqual(fps / len(normals), 0.02)

    def test_all_attacks_detected(self):
        for atk in ATTACK_GENERATORS:
            samples = [w for w in self.test_windows if w.label == atk]
            hits = sum(1 for w in samples if self.detector.predict_window(w).is_attack)
            self.assertGreaterEqual(hits / len(samples), 0.95, f"Low detection for {atk}")


if __name__ == "__main__":
    unittest.main()
