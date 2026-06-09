from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import re
from pathlib import Path
from typing import Any

import joblib

from ml.constants import FEATURE_COLUMNS, MBTI_CLASSES


class ModelLoadError(RuntimeError):
    pass


@dataclass(slots=True)
class LoadedModelBundle:
    model: Any
    label_encoder: Any
    scaler: Any | None
    feature_columns: list[str]
    version: str
    model_name: str
    artifact_path: Path
    loaded_at: datetime
    metrics: dict[str, Any]
    classes: list[str]


def _version_key(value: str) -> tuple[int, ...]:
    numbers = [int(part) for part in re.findall(r"\d+", value)]
    return tuple(numbers) if numbers else (0,)


def _discover_artifacts(model_dir: Path, requested_version: str | None) -> list[Path]:
    if not model_dir.exists():
        return []

    if requested_version:
        candidates = [
            model_dir / f"mbti_model_{requested_version}.joblib",
            model_dir / requested_version / f"mbti_model_{requested_version}.joblib",
            model_dir / f"mbti_model_v{requested_version}.joblib",
            model_dir / requested_version / f"mbti_model_v{requested_version}.joblib",
        ]
        existing = [path for path in candidates if path.exists()]
        if existing:
            return existing

    joblibs = list(model_dir.rglob("*.joblib"))
    joblibs.sort(key=lambda path: (path.stat().st_mtime, _version_key(path.stem)))
    return joblibs


def _extract_version(artifact_path: Path, bundle: dict[str, Any]) -> str:
    if isinstance(bundle.get("version"), str) and bundle["version"]:
        return bundle["version"]

    metadata_path = artifact_path.with_suffix(".json")
    if metadata_path.exists():
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            if isinstance(metadata.get("version"), str):
                return metadata["version"]
        except json.JSONDecodeError:
            pass

    return artifact_path.stem.replace("mbti_model_", "")


def load_model_bundle(model_dir: Path, requested_version: str | None = None) -> LoadedModelBundle:
    artifacts = _discover_artifacts(model_dir, requested_version)
    if not artifacts:
        raise ModelLoadError(f"No .joblib artifacts found in {model_dir}")

    artifact_path = artifacts[-1]
    bundle = joblib.load(artifact_path)

    if isinstance(bundle, dict):
        model = bundle.get("model")
        label_encoder = bundle.get("label_encoder")
        scaler = bundle.get("scaler")
        feature_columns = list(bundle.get("feature_columns") or FEATURE_COLUMNS)
        metrics = dict(bundle.get("metrics") or {})
        model_name = str(bundle.get("model_name") or (model.__class__.__name__ if model is not None else "UnknownModel"))
        classes = list(getattr(label_encoder, "classes_", MBTI_CLASSES))
        version = _extract_version(artifact_path, bundle)
    else:
        model = bundle
        label_encoder = None
        scaler = None
        feature_columns = FEATURE_COLUMNS
        metrics = {}
        model_name = model.__class__.__name__
        classes = MBTI_CLASSES
        version = artifact_path.stem

    if model is None or label_encoder is None:
        raise ModelLoadError("The model bundle must contain both a trained model and a label encoder.")

    return LoadedModelBundle(
        model=model,
        label_encoder=label_encoder,
        scaler=scaler,
        feature_columns=feature_columns,
        version=version,
        model_name=model_name,
        artifact_path=artifact_path,
        loaded_at=datetime.now(timezone.utc),
        metrics=metrics,
        classes=classes,
    )
