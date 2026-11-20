"""Small labeled fixtures verify mechanics; measured results come only from real CSV runs."""
import tempfile
import unittest
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from ml.eda import FEATURE_COLUMNS, TARGET
from ml.src.feature_engineering import SensorFeatures, DERIVED_COLUMNS
from ml.src.preprocessing import audit, split_indices
from ml.src.train import make_pipeline, choose_threshold
from ml.src.predict import FailureRiskModel, sensor_frame
from ml.contract import CONTRACTS
import json


def fixture():
    return pd.DataFrame({"Type": ["L", "M", "H", "L", "M", "H"],
        "Air temperature [K]": [298., 299., 300., 301., 302., 303.],
        "Process temperature [K]": [308., 309., 310., 311., 312., 313.],
        "Rotational speed [rpm]": [1200., 1300., 1400., 1500., 1600., 1700.],
        "Torque [Nm]": [30., 35., 40., 45., 50., 55.], "Tool wear [min]": [0., 5., 10., 15., 20., 25.]})


class PipelineTests(unittest.TestCase):
    def test_physical_features_and_allowlist(self):
        X = fixture().assign(**{TARGET: 1, "TWF": 1, "UDI": 9})
        out = SensorFeatures(derived=True).fit_transform(X)
        self.assertEqual(list(out), FEATURE_COLUMNS + DERIVED_COLUMNS)
        np.testing.assert_allclose(out[DERIVED_COLUMNS[0]], 10.)
        self.assertAlmostEqual(out[DERIVED_COLUMNS[1]].iloc[0], 30 * 1200 * 2 * np.pi / 60)
        pd.testing.assert_frame_equal(SensorFeatures().fit_transform(X), X[FEATURE_COLUMNS])

    def test_stratified_splits_repeat_and_do_not_overlap(self):
        frame = pd.DataFrame({TARGET: [0]*80 + [1]*20})
        a, b = split_indices(frame), split_indices(frame)
        self.assertEqual([len(a[k]) for k in a], [60, 20, 20])
        for key in a:
            np.testing.assert_array_equal(a[key], b[key])
            self.assertEqual(frame.iloc[a[key]][TARGET].mean(), 0.2)
        self.assertEqual(len(set.union(*(set(v) for v in a.values()))), 100)
        self.assertFalse(set(a['train']) & set(a['test']))
        self.assertFalse(set(a['train']) & set(a['validation']))
        self.assertFalse(set(a['validation']) & set(a['test']))

    def test_transformers_fit_on_training_only(self):
        train = fixture()
        train.loc[0, 'Torque [Nm]'] = np.nan
        pipe = make_pipeline('logistic_regression', derived=True)
        pipe.fit(train, [0, 1, 0, 1, 0, 1])
        numeric = pipe.named_steps['preprocess'].named_transformers_['numeric']
        engineered = SensorFeatures(derived=True).fit_transform(train)
        expected = engineered.drop(columns='Type').median().to_numpy()
        np.testing.assert_allclose(numeric['imputer'].statistics_, expected)
        means = numeric['scaler'].mean_.copy()
        validation = fixture()
        validation['Torque [Nm]'] = 100000.
        pipe.predict_proba(validation)
        np.testing.assert_array_equal(numeric['scaler'].mean_, means)
        self.assertEqual(pipe[:-1].get_feature_names_out().shape[0], 10)

    def test_threshold_policy_and_ineligible_case(self):
        threshold, eligible = choose_threshold([1, 1, 0, 0], np.array([.8, .4, .3, .1]))
        self.assertTrue(eligible)
        self.assertEqual(threshold, .4)
        _, eligible = choose_threshold([1, 0], np.array([.1, .9]), precision_floor=.75)
        self.assertFalse(eligible)

    def test_saved_wrapper_preserves_threshold_and_predictions(self):
        X = fixture()
        pipe = make_pipeline('logistic_regression').fit(X, [0, 1, 0, 1, 0, 1])
        model = FailureRiskModel(pipe, .2, 'illustrative-test-model')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'test.joblib'
            joblib.dump(model, path)
            restored = joblib.load(path)
            np.testing.assert_array_equal(restored.predict_proba(X), model.predict_proba(X))
            np.testing.assert_array_equal(restored.predict(X), (pipe.predict_proba(X)[:, 1] >= .2).astype(int))

    def test_wire_input_units_and_label_rejection(self):
        payload = json.loads((CONTRACTS / 'examples/sensor-input.json').read_text())
        X = sensor_frame(payload)
        self.assertEqual(list(X), FEATURE_COLUMNS)
        self.assertEqual(X['Air temperature [K]'].iloc[0], payload['air_temperature_k'])
        self.assertEqual(X['Torque [Nm]'].iloc[0], payload['torque_nm'])
        with self.assertRaises(ValueError):
            sensor_frame(dict(payload, TWF=1))

    def test_duplicate_and_invalid_rows_require_explicit_action(self):
        frame = fixture().assign(**{TARGET: [0, 1, 0, 1, 0, 1]})
        with self.assertRaisesRegex(ValueError, 'grouping policy'):
            audit(pd.concat([frame, frame.iloc[[0]]], ignore_index=True))
        frame.loc[0, 'Torque [Nm]'] = -1
        with self.assertRaisesRegex(ValueError, 'contract domain'):
            audit(frame)
