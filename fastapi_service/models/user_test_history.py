from __future__ import annotations

from sqlalchemy import Column, DateTime, Float, Integer, String, Text, func

from fastapi_service.core.database import Base


class UserTestHistory(Base):
    __tablename__ = "user_test_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    predicted_mbti = Column(String(10), nullable=False)
    confidence_score = Column(Float, nullable=False)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    model_version = Column(String(50), nullable=False)
    probabilities_json = Column(Text, nullable=True)
