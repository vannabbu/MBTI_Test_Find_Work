from __future__ import annotations

import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from fastapi_service.core.database import get_db
from fastapi_service.schemas.prediction import (
    MBTIHistoryDetailResponse,
    MBTIHistoryItemResponse,
    MBTIModelInfoResponse,
    MBTIPredictionRequest,
    MBTIPredictionResponse,
)
from fastapi_service.services.prediction_service import PredictionError, PredictionService
from fastapi_service.services.result_repository import ResultRepository


router = APIRouter()
logger = logging.getLogger(__name__)


def get_prediction_service(request: Request) -> PredictionService:
    service = getattr(request.app.state, "prediction_service", None)
    if service is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Model is not loaded yet.")
    return service


@router.post("/predict", response_model=MBTIPredictionResponse)
def predict(payload: MBTIPredictionRequest, service: PredictionService = Depends(get_prediction_service)):
    try:
        logger.info("/predict payload user_id=%s answers=%s", payload.user_id, payload.answers)
        prediction, _ = service.predict(payload)
        logger.info("/predict result=%s confidence=%s", prediction.prediction, prediction.confidence)
        return prediction
    except PredictionError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc


@router.post("/predict-and-save", response_model=MBTIPredictionResponse)
def predict_and_save(
    payload: MBTIPredictionRequest,
    db: Session = Depends(get_db),
    service: PredictionService = Depends(get_prediction_service),
):
    try:
        logger.info("/predict-and-save payload user_id=%s answers=%s", payload.user_id, payload.answers)
        prediction, payload_data = service.predict(payload)
        logger.info("/predict-and-save prediction=%s confidence=%s probabilities=%s", prediction.prediction, prediction.confidence, prediction.probabilities)
    except PredictionError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    repository = ResultRepository()
    try:
        saved_id = repository.save_prediction(
            db,
            user_id=payload.user_id,
            prediction=prediction.prediction,
            confidence=prediction.confidence,
            probabilities=prediction.probabilities,
            feature_payload=payload_data["features"],
            raw_answers=payload_data["raw_answers"],
            model_version=prediction.model_version,
            age=payload.age,
            gender=payload.gender,
        )
        history_id = repository.save_history(
            db,
            user_id=payload.user_id,
            predicted_mbti=prediction.prediction,
            confidence_score=prediction.confidence,
            model_version=prediction.model_version,
            probabilities=prediction.probabilities,
        )
        prediction.saved = True
        prediction.saved_record_id = saved_id
        prediction.history_id = history_id
        prediction.warnings = []
        prediction.save_message = f"Prediction saved successfully. History record: {history_id}."
        logger.info("/predict-and-save response=%s", prediction.model_dump())
    except Exception as exc:
        db.rollback()
        prediction.saved = False
        prediction.save_message = f"Prediction generated but could not be saved: {exc}"

    return prediction


@router.get("/history/{user_id}", response_model=list[MBTIHistoryItemResponse])
def history(user_id: int, db: Session = Depends(get_db)):
    repository = ResultRepository()
    items, _ = repository.list_history(db, user_id=user_id, offset=0, limit=1000)
    return [
        MBTIHistoryItemResponse(
            id=item.id,
            mbti=item.predicted_mbti,
            confidence=item.confidence_score,
            created_at=item.created_at.isoformat(sep=" ", timespec="seconds"),
            model_version=item.model_version,
        )
        for item in items
    ]


@router.get("/history/{user_id}/details/{history_id}", response_model=MBTIHistoryDetailResponse)
def history_detail(user_id: int, history_id: int, db: Session = Depends(get_db)):
    repository = ResultRepository()
    item = repository.get_history_detail(db, user_id=user_id, history_id=history_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="History item not found.")

    probabilities = {}
    if item.probabilities_json:
        try:
            loaded = json.loads(item.probabilities_json)
            if isinstance(loaded, dict):
                probabilities = {str(key): float(value) for key, value in loaded.items()}
        except json.JSONDecodeError:
            probabilities = {}

    top_3 = sorted(probabilities.items(), key=lambda pair: pair[1], reverse=True)[:3]
    return MBTIHistoryDetailResponse(
        id=item.id,
        mbti=item.predicted_mbti,
        confidence=item.confidence_score,
        created_at=item.created_at.isoformat(sep=" ", timespec="seconds"),
        model_version=item.model_version,
        probabilities=probabilities,
        top_3_alternatives=[{"mbti": mbti, "confidence": score} for mbti, score in top_3],
    )


@router.get("/model-info", response_model=MBTIModelInfoResponse)
def model_info(service: PredictionService = Depends(get_prediction_service)):
    return service.model_info()
