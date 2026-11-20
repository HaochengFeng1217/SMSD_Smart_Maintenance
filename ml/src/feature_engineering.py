"""Stateless physical features calculated exclusively from allowed sensor inputs."""
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from ml.eda import FEATURE_COLUMNS

DERIVED_COLUMNS = ["Temperature difference [K]", "Mechanical power [W]"]


class SensorFeatures(TransformerMixin, BaseEstimator):
    def __init__(self, derived=False):
        self.derived = derived

    def fit(self, X, y=None):
        self.n_features_in_ = len(FEATURE_COLUMNS)
        self.feature_names_in_ = np.asarray(FEATURE_COLUMNS, dtype=object)
        return self

    def transform(self, X):
        # Explicit selection excludes labels, identifiers, metadata and future columns.
        out = X.loc[:, FEATURE_COLUMNS].copy()
        if self.derived:
            out[DERIVED_COLUMNS[0]] = out["Process temperature [K]"] - out["Air temperature [K]"]
            out[DERIVED_COLUMNS[1]] = out["Torque [Nm]"] * out["Rotational speed [rpm]"] * (2 * np.pi / 60)
        return out

    def get_feature_names_out(self, input_features=None):
        return np.asarray(FEATURE_COLUMNS + (DERIVED_COLUMNS if self.derived else []), dtype=object)
