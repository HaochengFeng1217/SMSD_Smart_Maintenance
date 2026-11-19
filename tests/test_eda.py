import tempfile
import unittest
from pathlib import Path
import pandas as pd
from ml.eda import load_ai4i, predictors, FEATURE_COLUMNS, SENSOR_COLUMNS, EXPECTED_COLUMNS, EXCLUDED_COLUMNS, TARGET
from iot.simulator import COLUMNS


class EDABoundaryTests(unittest.TestCase):
    def test_allowlist_excludes_present_and_future_outcomes(self):
        frame = pd.DataFrame({c: [0] for c in [*EXPECTED_COLUMNS, "future_failure_outcome"]})
        self.assertEqual(list(predictors(frame)), FEATURE_COLUMNS)
        self.assertTrue(set(predictors(frame)).isdisjoint([TARGET, *EXCLUDED_COLUMNS]))
        self.assertEqual(SENSOR_COLUMNS, COLUMNS)

    def test_missing_csv_fails_without_substitution(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(FileNotFoundError, "No sample data"):
                load_ai4i(Path(directory) / "missing.csv")

    def test_invalid_target_rejected(self):
        frame = pd.DataFrame({c: [0] for c in EXPECTED_COLUMNS})
        frame["Type"] = "L"
        frame["Product ID"] = "illustrative-test-fixture"
        frame[TARGET] = 2
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.csv"
            frame.to_csv(path, index=False)
            with self.assertRaisesRegex(ValueError, "binary"):
                load_ai4i(path)
