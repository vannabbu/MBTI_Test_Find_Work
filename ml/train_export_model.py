from __future__ import annotations

import argparse
import json
from pathlib import Path
from datetime import datetime, timezone

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler

from .constants import FEATURE_COLUMNS


def _prepare_training_frame(dataset_path: Path, sheet_name: str) -> pd.DataFrame:
    frame = pd.read_excel(dataset_path, sheet_name=sheet_name)
    if "MBTI_Type" not in frame.columns:
        raise ValueError("Dataset must contain an MBTI_Type column.")

    if "Gender" in frame.columns:
        frame = pd.get_dummies(frame, columns=["Gender"], drop_first=False)

    missing_columns = [column for column in FEATURE_COLUMNS if column not in frame.columns]
    if missing_columns:
        raise ValueError(f"Dataset is missing required columns: {missing_columns}")

    return frame


def train_model(dataset_path: Path, sheet_name: str, version: str, output_dir: Path) -> Path:
    frame = _prepare_training_frame(dataset_path, sheet_name)
    X = frame[FEATURE_COLUMNS]

    label_encoder = LabelEncoder()
    y = label_encoder.fit_transform(frame["MBTI_Type"])

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    candidates = {
        "random_forest": RandomForestClassifier(
            n_estimators=200,
            max_depth=15,
            min_samples_split=5,
            random_state=42,
            n_jobs=-1,
        ),
        "logistic_regression": LogisticRegression(max_iter=1000, random_state=42, C=1.0),
    }

    fitted_models = {}
    scores = {}

    for name, model in candidates.items():
        if name == "logistic_regression":
            model.fit(X_train_scaled, y_train)
            predictions = model.predict(X_test_scaled)
        else:
            model.fit(X_train, y_train)
            predictions = model.predict(X_test)

        fitted_models[name] = model
        scores[name] = accuracy_score(y_test, predictions)

    best_name = max(scores, key=scores.get)
    best_model = fitted_models[best_name]
    inference_scaler = scaler if best_name == "logistic_regression" else None

    artifact_dir = output_dir / version
    artifact_dir.mkdir(parents=True, exist_ok=True)

    artifact_path = artifact_dir / f"mbti_model_{version}.joblib"
    metadata_path = artifact_dir / f"mbti_model_{version}.json"

    bundle = {
        "model": best_model,
        "label_encoder": label_encoder,
        "scaler": inference_scaler,
        "feature_columns": FEATURE_COLUMNS,
        "version": version,
        "model_name": best_name,
        "metrics": {
            "validation_accuracy": scores[best_name],
            "candidate_scores": scores,
            "classification_report": classification_report(
                y_test,
                best_model.predict(X_test_scaled if inference_scaler else X_test),
                output_dict=True,
            ),
        },
    }

    joblib.dump(bundle, artifact_path)
    metadata_path.write_text(
        json.dumps(
            {
                "version": version,
                "model_name": best_name,
                "validation_accuracy": scores[best_name],
                "training_date": datetime.now(timezone.utc).isoformat(),
                "feature_columns": FEATURE_COLUMNS,
                "classes": list(label_encoder.classes_),
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    return artifact_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Train and export the MBTI model bundle.")
    parser.add_argument("--dataset", required=True, help="Path to the Excel dataset used in the notebook.")
    parser.add_argument("--sheet", default="MBTI_Dataset", help="Excel sheet name containing the data.")
    parser.add_argument("--version", default="v1", help="Model version label.")
    parser.add_argument("--output-dir", default="ml/artifacts", help="Where the versioned model bundle will be written.")
    args = parser.parse_args()

    artifact_path = train_model(
        dataset_path=Path(args.dataset),
        sheet_name=args.sheet,
        version=args.version,
        output_dir=Path(args.output_dir),
    )
    print(f"Saved model bundle to {artifact_path}")


if __name__ == "__main__":
    main()
