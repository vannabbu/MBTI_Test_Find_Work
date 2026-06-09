from __future__ import annotations

from sqlalchemy import Column, DateTime, Float, Integer, String, Text, func

from fastapi_service.core.database import Base


class MLPredictionResult(Base):
    __tablename__ = "ml_prediction_results"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True, index=True)
    prediction = Column(String(10), nullable=False)
    confidence = Column(Float, nullable=False)
    probabilities_json = Column(Text, nullable=False)
    feature_payload_json = Column(Text, nullable=False)
    raw_answers_json = Column(Text, nullable=False)
    model_version = Column(String(50), nullable=False)
    age = Column(Integer, nullable=True)
    gender = Column(String(20), nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
