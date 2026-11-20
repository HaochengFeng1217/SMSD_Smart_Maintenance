"""Auditing and deterministic stratified splits; no fitted full-dataset transforms."""
import hashlib
import json
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from ml.eda import FEATURE_COLUMNS, SENSOR_COLUMNS, TARGET
from ml.src.feature_engineering import DERIVED_COLUMNS

SEED = 42


def audit(frame):
    sensors = list(SENSOR_COLUMNS.values())
    invalid = {c: int(((frame[c] <= 0) if "temperature" in c else (frame[c] < 0)).sum()) for c in sensors}
    report = {
        "shape": list(frame.shape), "missing_by_column": frame.isna().sum().astype(int).to_dict(),
        "full_duplicates": int(frame.duplicated().sum()),
        "predictor_duplicates": int(frame.duplicated(subset=FEATURE_COLUMNS).sum()),
        "invalid_sensor_values": invalid,
        "target_counts": {str(k): int(v) for k, v in frame[TARGET].value_counts().sort_index().items()},
        "sensor_statistics": frame[sensors].describe().to_dict(),
    }
    if any(invalid.values()):
        raise ValueError("Sensor values violate the v1 contract domain")
    if report["predictor_duplicates"]:
        raise ValueError("Repeated predictor rows need an explicit grouping policy before splitting")
    if frame[FEATURE_COLUMNS].isna().all().any():
        raise ValueError("An entirely missing feature cannot be imputed reliably")
    # Missing numeric/categorical predictors are imputed inside training-only pipelines.
    # Finite values and target/type domains are checked by load_ai4i before this function.
    return report


def split_indices(frame, seed=SEED):
    indices = np.arange(len(frame))
    development, test = train_test_split(indices, test_size=0.2, stratify=frame[TARGET], random_state=seed)
    train, validation = train_test_split(development, test_size=0.25,
        stratify=frame.iloc[development][TARGET], random_state=seed)
    splits = {"train": train, "validation": validation, "test": test}
    sets = [set(x) for x in splits.values()]
    assert not (sets[0] & sets[1] or sets[0] & sets[2] or sets[1] & sets[2])
    assert set.union(*sets) == set(indices)
    return splits


def split_manifest(frame, splits):
    return {name: {"rows": len(idx),
                   "positive_count": int(frame.iloc[idx][TARGET].sum()),
                   "indices_sha256": hashlib.sha256(json.dumps(idx.tolist()).encode()).hexdigest()}
            for name, idx in splits.items()}


def preprocessor(derived=False):
    numeric = list(SENSOR_COLUMNS.values()) + (DERIVED_COLUMNS if derived else [])
    return ColumnTransformer([
        ("numeric", Pipeline([("imputer", SimpleImputer(strategy="median")),
                              ("scaler", StandardScaler())]), numeric),
        ("type", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")),
                           ("encoder", OneHotEncoder(handle_unknown="error", sparse_output=False))]), ["Type"]),
    ], remainder="drop", verbose_feature_names_out=True)
