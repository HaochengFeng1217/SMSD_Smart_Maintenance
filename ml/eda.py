"""Strict AI4I loading and an explicit leakage-safe predictor allowlist; no training."""
from pathlib import Path
import numpy as np
import pandas as pd

TARGET = "Machine failure"
SENSOR_COLUMNS = {
    "air_temperature_k": "Air temperature [K]",
    "process_temperature_k": "Process temperature [K]",
    "rotational_speed_rpm": "Rotational speed [rpm]",
    "torque_nm": "Torque [Nm]",
    "tool_wear_min": "Tool wear [min]",
}
FEATURE_COLUMNS = ["Type", *SENSOR_COLUMNS.values()]
EXCLUDED_COLUMNS = ["UDI", "Product ID", "TWF", "HDF", "PWF", "OSF", "RNF"]
EXPECTED_COLUMNS = ["UDI", "Product ID", *FEATURE_COLUMNS, TARGET, *EXCLUDED_COLUMNS[2:]]


def load_ai4i(path):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(
            f"CSV not found: {path}. Follow ml/README.md to download the Kaggle "
            "AI4I 2020 CSV to data/raw/ai4i2020.csv, or set AI4I_CSV. No sample data is substituted."
        )
    frame = pd.read_csv(path, encoding="utf-8-sig")
    if set(frame.columns) != set(EXPECTED_COLUMNS):
        raise ValueError(f"Unexpected AI4I schema. Missing: {set(EXPECTED_COLUMNS)-set(frame.columns)}; "
                         f"extra: {set(frame.columns)-set(EXPECTED_COLUMNS)}")
    if frame.empty:
        raise ValueError("CSV has no rows")
    numeric = [c for c in EXPECTED_COLUMNS if c not in ["Product ID", "Type"]]
    for col in numeric:
        if not pd.api.types.is_numeric_dtype(frame[col]):
            raise ValueError(f"Expected numeric values in {col}")
        if np.isinf(frame[col].to_numpy(dtype=float)).any():
            raise ValueError(f"Infinite values in {col}")
    if frame[TARGET].isna().any() or not set(frame[TARGET].unique()) <= {0, 1}:
        raise ValueError("Machine failure must contain only non-missing binary 0/1 labels")
    if not set(frame["Type"].dropna().unique()) <= {"L", "M", "H"}:
        raise ValueError("Type must be L, M or H")
    # Preserve missing predictor values and duplicates for EDA; never silently clean.
    return frame


def predictors(frame):
    """Select exactly six observable inputs, never target/identifiers/failure flags."""
    return frame.loc[:, FEATURE_COLUMNS].copy()
