from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from fastapi_service.models.prediction_result import MLPredictionResult
from fastapi_service.models.user_test_history import UserTestHistory


class ResultRepository:
    def save_prediction(
        self,
        db: Session,
        *,
        user_id: int | None,
        prediction: str,
        confidence: float,
        probabilities: dict[str, float],
        feature_payload: dict[str, Any],
        raw_answers: dict[str, Any],
        model_version: str,
        age: int | None,
        gender: str | None,
    ) -> int:
        record = MLPredictionResult(
            user_id=user_id,
            prediction=prediction,
            confidence=confidence,
            probabilities_json=json.dumps(probabilities),
            feature_payload_json=json.dumps(feature_payload),
            raw_answers_json=json.dumps(raw_answers),
            model_version=model_version,
            age=age,
            gender=gender,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record.id

    def save_history(
        self,
        db: Session,
        *,
        user_id: int | None,
        predicted_mbti: str,
        confidence_score: float,
        model_version: str,
        probabilities: dict[str, float] | None = None,
    ) -> int:
        if user_id is None:
            raise ValueError("user_id is required to save history")

        record = UserTestHistory(
            user_id=user_id,
            predicted_mbti=predicted_mbti,
            confidence_score=confidence_score,
            model_version=model_version,
            probabilities_json=json.dumps(probabilities or {}),
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record.id

    def list_history(self, db: Session, *, user_id: int, offset: int = 0, limit: int = 10):
        query = (
            db.query(UserTestHistory)
            .filter(UserTestHistory.user_id == user_id)
            .order_by(UserTestHistory.created_at.desc(), UserTestHistory.id.desc())
        )
        total = query.count()
        items = query.offset(offset).limit(limit).all()
        return items, total

    def get_history_detail(self, db: Session, *, user_id: int, history_id: int):
        return (
            db.query(UserTestHistory)
            .filter(UserTestHistory.user_id == user_id, UserTestHistory.id == history_id)
            .first()
        )
