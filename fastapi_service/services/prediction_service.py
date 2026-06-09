from __future__ import annotations

from typing import Any

import numpy as np

from ml.constants import MBTI_CLASSES
from ml.feature_engineering import build_engineered_features, build_feature_frame

from fastapi_service.core.config import settings
from fastapi_service.schemas.prediction import MBTIModelInfoResponse, MBTIPredictionRequest, MBTIPredictionResponse
from fastapi_service.services.model_loader import LoadedModelBundle, load_model_bundle


class PredictionError(RuntimeError):
    pass


class PredictionService:
    def __init__(self, bundle: LoadedModelBundle):
        self.bundle = bundle

    @classmethod
    def from_settings(cls) -> "PredictionService":
        bundle = load_model_bundle(settings.model_dir, settings.model_version)
        return cls(bundle)

    def predict(self, request: MBTIPredictionRequest) -> tuple[MBTIPredictionResponse, dict[str, Any]]:
        feature_frame = build_feature_frame(
            request.answers,
            age=request.age or settings.default_age,
            gender=request.gender or settings.default_gender,
        )

        ordered_frame = feature_frame[self.bundle.feature_columns]
        model_input = self.bundle.scaler.transform(ordered_frame) if self.bundle.scaler is not None else ordered_frame

        probabilities = self._predict_probabilities(model_input)
        predicted_index = int(np.argmax(probabilities))
        predicted_class = str(self.bundle.label_encoder.inverse_transform([predicted_index])[0])

        probability_map = {label: 0.0 for label in MBTI_CLASSES}
        for label, probability in zip(self.bundle.classes, probabilities):
            probability_map[str(label)] = float(probability)

        confidence = float(max(probability_map.values()))
        prediction = MBTIPredictionResponse(
            prediction=predicted_class,
            confidence=confidence,
            probabilities=probability_map,
            model_version=self.bundle.version,
        )

        feature_payload = build_engineered_features(
            request.answers,
            age=request.age or settings.default_age,
            gender=request.gender or settings.default_gender,
        )

        return prediction, {
            "features": feature_payload,
            "raw_answers": request.answers,
        }

    def _predict_probabilities(self, model_input: Any) -> np.ndarray:
        if hasattr(self.bundle.model, "predict_proba"):
            probabilities = self.bundle.model.predict_proba(model_input)[0]
            return np.asarray(probabilities, dtype=float)

        if hasattr(self.bundle.model, "decision_function"):
            decision_values = np.asarray(self.bundle.model.decision_function(model_input))[0]
            softmax = np.exp(decision_values - np.max(decision_values))
            return softmax / softmax.sum()

        raise PredictionError("The loaded model does not expose probability outputs.")

    def model_info(self) -> MBTIModelInfoResponse:
        validation_accuracy = self.bundle.metrics.get("validation_accuracy")
        training_date = self.bundle.metrics.get("training_date")
        return MBTIModelInfoResponse(
            model_name=self.bundle.model_name,
            model_version=self.bundle.version,
            artifact_path=str(self.bundle.artifact_path),
            loaded_at=self.bundle.loaded_at.isoformat(),
            training_date=str(training_date) if training_date is not None else None,
            validation_accuracy=float(validation_accuracy) if validation_accuracy is not None else None,
            feature_columns=self.bundle.feature_columns,
            classes=list(self.bundle.classes),
            scaler_enabled=self.bundle.scaler is not None,
            metrics=self.bundle.metrics,
        )
