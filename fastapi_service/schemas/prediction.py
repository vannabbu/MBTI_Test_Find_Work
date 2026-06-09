from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator


class MBTIPredictionRequest(BaseModel):
    user_id: int | None = None
    age: int | None = Field(default=None, ge=10, le=100)
    gender: str | None = Field(default=None, max_length=20)
    answers: dict[str, int]

    @field_validator("gender")
    @classmethod
    def normalize_gender(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().capitalize()
        if normalized not in {"Female", "Male", "Other"}:
            raise ValueError("gender must be Female, Male, or Other")
        return normalized

    @field_validator("answers")
    @classmethod
    def validate_answers(cls, value: dict[str, int]) -> dict[str, int]:
        if not value:
            raise ValueError("answers cannot be empty")

        normalized: dict[str, int] = {}
        for key, score in value.items():
            try:
                question_id = int(key)
                numeric_score = int(score)
            except (TypeError, ValueError) as exc:
                raise ValueError("answers must contain numeric question ids and scores") from exc

            if question_id < 1 or question_id > 70:
                raise ValueError("question ids must be between 1 and 70")
            if numeric_score < 1 or numeric_score > 5:
                raise ValueError("scores must be between 1 and 5")

            normalized[str(question_id)] = numeric_score

        return normalized


class MBTIPredictionResponse(BaseModel):
    prediction: str
    confidence: float
    probabilities: dict[str, float]
    model_version: str
    saved: bool = False
    saved_record_id: int | None = None
    history_id: int | None = None
    save_message: str | None = None
    warnings: list[str] = Field(default_factory=list)


class MBTIModelInfoResponse(BaseModel):
    model_name: str
    model_version: str
    artifact_path: str
    loaded_at: str
    training_date: str | None = None
    validation_accuracy: float | None = None
    feature_columns: list[str]
    classes: list[str]
    scaler_enabled: bool
    metrics: dict[str, Any]


class MBTIHistoryItemResponse(BaseModel):
    id: int
    mbti: str
    confidence: float
    created_at: str
    model_version: str


class MBTIHistoryDetailResponse(BaseModel):
    id: int
    mbti: str
    confidence: float
    created_at: str
    model_version: str
    probabilities: dict[str, float]
    top_3_alternatives: list[dict[str, Any]]
