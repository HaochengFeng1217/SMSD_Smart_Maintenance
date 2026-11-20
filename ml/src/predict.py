"""Local trusted-artifact inference helper; not an HTTP service or API response."""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import joblib
import pandas as pd
from ml.contract import validate
from ml.eda import SENSOR_COLUMNS, FEATURE_COLUMNS


@dataclass
class FailureRiskModel:
    pipeline: object
    threshold: float
    model_version: str

    def predict_proba(self, X):
        return self.pipeline.predict_proba(X.loc[:, FEATURE_COLUMNS])

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= self.threshold).astype(int)


def sensor_frame(payload):
    validate(payload)
    return pd.DataFrame([{ "Type": payload["type"],
                          **{csv: payload[key] for key, csv in SENSOR_COLUMNS.items()} }], columns=FEATURE_COLUMNS)


def predict_payload(model, payload):
    X = sensor_frame(payload)
    score = float(model.predict_proba(X)[0, 1])
    return {"predicted_failure": bool(score >= model.threshold), "model_score": score,
            "threshold": model.threshold, "model_version": model.model_version,
            "score_semantics": "Uncalibrated classifier score; not a real-world failure probability."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=Path("ml/models/phase2_pipeline.joblib"))
    parser.add_argument("--input", type=Path, required=True)
    args = parser.parse_args()
    # Only load artifacts produced locally by our own training code. joblib is executable.
    model = joblib.load(args.model)
    print(json.dumps(predict_payload(model, json.loads(args.input.read_text())), indent=2))


if __name__ == "__main__":
    main()
