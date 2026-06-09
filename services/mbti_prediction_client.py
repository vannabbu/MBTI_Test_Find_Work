from __future__ import annotations

import logging
import os
from typing import Any

import requests

logger = logging.getLogger(__name__)


class MBTIPredictionClientError(RuntimeError):
    pass


def _base_url() -> str:
    return os.getenv("MBTI_MODEL_SERVICE_URL", "http://localhost:8001").rstrip("/")


def predict_and_save_mbti(
    *,
    answers: dict[int, int],
    user_id: int | None = None,
    age: int | None = None,
    gender: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "answers": {str(k): v for k, v in answers.items()},
    }
    if user_id is not None:
        payload["user_id"] = user_id
    if age is not None:
        payload["age"] = age
    if gender is not None:
        payload["gender"] = gender

    url = f"{_base_url()}/predict-and-save"
    timeout = float(os.getenv("MBTI_MODEL_SERVICE_TIMEOUT", "20"))

    logger.info("POST %s  user_id=%s  answers_count=%d", url, user_id, len(answers))

    try:
        response = requests.post(url, json=payload, timeout=timeout)
    except requests.ConnectionError as exc:
        raise MBTIPredictionClientError(
            f"Cannot connect to FastAPI service at {_base_url()}: {exc}"
        ) from exc
    except requests.Timeout as exc:
        raise MBTIPredictionClientError(
            f"FastAPI service timed out after {timeout}s"
        ) from exc
    except requests.RequestException as exc:
        raise MBTIPredictionClientError(f"HTTP error: {exc}") from exc

    try:
        data = response.json()
    except ValueError as exc:
        raise MBTIPredictionClientError(
            f"Invalid JSON from FastAPI (status={response.status_code}): {response.text[:200]}"
        ) from exc

    if response.status_code >= 400:
        detail = data.get("detail") if isinstance(data, dict) else str(data)
        raise MBTIPredictionClientError(
            f"FastAPI returned HTTP {response.status_code}: {detail}"
        )

    if not isinstance(data, dict):
        raise MBTIPredictionClientError("FastAPI returned unexpected payload type.")

    logger.info(
        "FastAPI prediction: %s  confidence=%.3f  saved=%s",
        data.get("prediction"),
        data.get("confidence", 0),
        data.get("saved"),
    )
    return data


def get_model_info() -> dict[str, Any]:
    url = f"{_base_url()}/model-info"
    timeout = float(os.getenv("MBTI_MODEL_SERVICE_TIMEOUT", "20"))
    try:
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        raise MBTIPredictionClientError(f"Cannot reach model-info endpoint: {exc}") from exc


def get_test_history(user_id: int) -> list[dict[str, Any]]:
    url = f"{_base_url()}/history/{user_id}"
    timeout = float(os.getenv("MBTI_MODEL_SERVICE_TIMEOUT", "20"))
    try:
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()
        data = response.json()
        return data if isinstance(data, list) else []
    except requests.RequestException as exc:
        logger.warning("get_test_history failed: %s", exc)
        return []


def get_test_history_detail(user_id: int, history_id: int) -> dict[str, Any]:
    url = f"{_base_url()}/history/{user_id}/details/{history_id}"
    timeout = float(os.getenv("MBTI_MODEL_SERVICE_TIMEOUT", "20"))
    try:
        response = requests.get(url, timeout=timeout)
        response.raise_for_status()
        data = response.json()
        return data if isinstance(data, dict) else {}
    except requests.RequestException as exc:
        logger.warning("get_test_history_detail failed: %s", exc)
        return {}