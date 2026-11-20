"""Train on 60%, select on 20% validation, evaluate only the frozen winner on 20% test."""
import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import subprocess
import joblib
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (auc, average_precision_score, balanced_accuracy_score,
    confusion_matrix, f1_score, fbeta_score, precision_recall_curve, precision_score, recall_score)
from sklearn.pipeline import Pipeline
from ml.eda import load_ai4i, predictors, TARGET, FEATURE_COLUMNS
from ml.src.feature_engineering import SensorFeatures
from ml.src.preprocessing import SEED, audit, preprocessor, split_indices, split_manifest
from ml.src.predict import FailureRiskModel

ROOT = Path(__file__).resolve().parents[2]
PRECISION_FLOOR = 0.5


def metrics(y, scores, threshold):
    predicted = (np.asarray(scores) >= threshold).astype(int)
    precision, recall, _ = precision_recall_curve(y, scores)
    tn, fp, fn, tp = confusion_matrix(y, predicted, labels=[0, 1]).ravel()
    return {
        "threshold": float(threshold), "precision": float(precision_score(y, predicted, zero_division=0)),
        "recall": float(recall_score(y, predicted, zero_division=0)),
        "f1": float(f1_score(y, predicted, zero_division=0)),
        "f2": float(fbeta_score(y, predicted, beta=2, zero_division=0)),
        "balanced_accuracy": float(balanced_accuracy_score(y, predicted)),
        "average_precision": float(average_precision_score(y, scores)),
        "pr_auc_trapezoid": float(auc(recall, precision)),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
        "false_positive_rate": float(fp / (tn + fp)),
    }


def choose_threshold(y_validation, scores, precision_floor=PRECISION_FLOOR):
    """Validation only. Maximize F2 subject to precision >= floor and positive recall."""
    p, r, thresholds = precision_recall_curve(y_validation, scores)
    p, r = p[:-1], r[:-1]
    f2 = np.divide(5 * p * r, 4 * p + r, out=np.zeros_like(p), where=(4 * p + r) > 0)
    eligible = np.flatnonzero((p >= precision_floor) & (r > 0))
    if not len(eligible):
        return 0.5, False
    # Deterministic tie order: F2, precision, then larger threshold.
    best = max(eligible, key=lambda i: (f2[i], p[i], thresholds[i]))
    return float(thresholds[best]), True


def candidate_specs():
    yield "dummy_prior", "dummy", False, None
    for family in ["logistic_regression", "random_forest"]:
        for derived in [False, True]:
            for weight in [None, "balanced"]:
                name = f"{family}__{'derived' if derived else 'base'}__{weight or 'unweighted'}"
                yield name, family, derived, weight


def make_pipeline(family, derived=False, weight=None):
    if family == "dummy":
        estimator = DummyClassifier(strategy="prior", random_state=SEED)
    elif family == "logistic_regression":
        estimator = LogisticRegression(C=1.0, class_weight=weight, max_iter=3000,
                                       solver="lbfgs", random_state=SEED)
    elif family == "random_forest":
        estimator = RandomForestClassifier(n_estimators=300, min_samples_leaf=2,
            max_features="sqrt", class_weight=weight, random_state=SEED, n_jobs=1)
    else:
        raise ValueError(f"Unknown family: {family}")
    return Pipeline([("features", SensorFeatures(derived=derived)),
                     ("preprocess", preprocessor(derived)), ("classifier", estimator)])


def select_candidate(X_train, y_train, X_validation, y_validation):
    rows, pipelines = [], {}
    for name, family, derived, weight in candidate_specs():
        pipe = make_pipeline(family, derived, weight)
        pipe.fit(X_train, y_train)
        scores = pipe.predict_proba(X_validation)[:, 1]
        threshold, eligible = choose_threshold(y_validation, scores)
        row = {"candidate": name, "family": family, "derived": derived, "class_weight": weight,
               "eligible": eligible, "validation": metrics(y_validation, scores, threshold),
               "validation_at_0_5": metrics(y_validation, scores, 0.5)}
        rows.append(row)
        pipelines[name] = pipe
        print(f"{name}: validation AP={row['validation']['average_precision']:.4f}, "
              f"F2={row['validation']['f2']:.4f}, eligible={eligible}", flush=True)
    eligible_rows = [row for row in rows if row["eligible"]]
    if not eligible_rows:
        raise RuntimeError("No model meets the predeclared validation precision floor; no test evaluation performed")
    winner = max(eligible_rows, key=lambda row: (row["validation"]["f2"],
        row["validation"]["precision"], row["validation"]["average_precision"], row["candidate"]))
    return rows, winner, pipelines[winner["candidate"]]


def run(csv_path, run_dir, model_path):
    csv_path, run_dir, model_path = Path(csv_path), Path(run_dir), Path(model_path)
    frame = load_ai4i(csv_path)
    quality = audit(frame)
    splits = split_indices(frame)
    X, y = predictors(frame), frame[TARGET]
    # Test features and labels never enter this selection function.
    rows, winner, pipeline = select_candidate(X.iloc[splits["train"]], y.iloc[splits["train"]],
        X.iloc[splits["validation"]], y.iloc[splits["validation"]])
    model = FailureRiskModel(pipeline=pipeline, threshold=winner["validation"]["threshold"],
                             model_version=f"phase2-{winner['candidate']}-seed{SEED}")
    # Freeze selection before accessing test data. Do not refit after threshold selection.
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "selection.json").write_text(json.dumps({"candidate": winner["candidate"],
        "threshold": model.threshold, "policy": "Max validation F2 subject to precision >= 0.5"}, indent=2)+"\n")
    test_X, test_y = X.iloc[splits["test"]], y.iloc[splits["test"]]
    test_scores = model.predict_proba(test_X)[:, 1]
    test_result = metrics(test_y, test_scores, model.threshold)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_path)
    reloaded = joblib.load(model_path)
    # Consistency check reuses the frozen scores; it does not select or retune anything.
    np.testing.assert_array_equal(reloaded.predict_proba(test_X)[:, 1], test_scores)
    np.testing.assert_array_equal(reloaded.predict(test_X), (test_scores >= model.threshold).astype(int))
    source_files = ["ml/eda.py", "ml/src/feature_engineering.py", "ml/src/preprocessing.py",
                    "ml/src/predict.py", "ml/src/train.py", "ml/requirements.lock.txt"]
    result = {
        "dataset_sha256": hashlib.sha256(csv_path.read_bytes()).hexdigest(),
        "base_git_commit_at_run": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "source_sha256": {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in source_files},
        "python": platform.python_version(), "platform": f"{platform.system()} {platform.machine()}",
        "packages": {p: version(p) for p in ["numpy", "pandas", "scikit-learn", "joblib"]},
        "seed": SEED, "quality": quality, "splits": split_manifest(frame, splits),
        "policy": {"precision_floor": PRECISION_FLOOR, "maximize": "validation F2",
                   "beta": 2, "test_used_for_selection": False, "refit_after_selection": False},
        "candidates": rows, "selected_candidate": winner["candidate"],
        "threshold": model.threshold, "test": test_result,
        "transformed_feature_names": pipeline[:-1].get_feature_names_out().tolist(),
        "model_version": model.model_version, "reload_predictions_equal": True,
        "test_scores_sha256": hashlib.sha256(test_scores.tobytes()).hexdigest(),
        "model_sha256": hashlib.sha256(model_path.read_bytes()).hexdigest(),
    }
    metadata = {k: result[k] for k in ["selected_candidate", "threshold", "model_version",
        "model_sha256", "dataset_sha256", "source_sha256", "packages", "transformed_feature_names", "policy", "test"]}
    metadata.update({"score_semantics": "Uncalibrated classifier score, not a calibrated real-world probability.",
        "raw_features": {"Type": "L/M/H", "Air temperature [K]": "Kelvin", "Process temperature [K]": "Kelvin",
                         "Rotational speed [rpm]": "rpm", "Torque [Nm]": "Nm", "Tool wear [min]": "min"},
        "artifact": model_path.name})
    model_path.with_suffix(".metadata.json").write_text(json.dumps(metadata, indent=2)+"\n")
    (run_dir / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    (run_dir / "split_indices.json").write_text(json.dumps({k: v.tolist() for k,v in splits.items()})+"\n")
    np.savez_compressed(run_dir / "test_predictions.npz", indices=splits["test"],
        labels=test_y.to_numpy(), scores=test_scores, predictions=model.predict(test_X))
    print(json.dumps({"selected": winner["candidate"], "test": test_result}, indent=2))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=ROOT / "data/raw/ai4i2020.csv")
    parser.add_argument("--run-dir", type=Path, default=ROOT / "ml/reports/phase2")
    parser.add_argument("--model", type=Path, default=ROOT / "ml/models/phase2_pipeline.joblib")
    args = parser.parse_args()
    run(args.csv, args.run_dir, args.model)


if __name__ == "__main__":
    main()
