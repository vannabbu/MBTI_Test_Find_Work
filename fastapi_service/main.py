from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
import sys

if __package__ is None or __package__ == "":
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from fastapi_service.api.routes import router
from fastapi_service.core.config import settings
from fastapi_service.core.database import Base, engine
from fastapi_service.services.model_loader import ModelLoadError
from fastapi_service.services.prediction_service import PredictionService
from fastapi_service import models as _models  # noqa: F401


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    try:
        app.state.prediction_service = PredictionService.from_settings()
        app.state.model_load_error = None
    except ModelLoadError as exc:
        app.state.prediction_service = None
        app.state.model_load_error = str(exc)
    yield


app = FastAPI(title=settings.app_name, version=settings.app_version, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins if settings.cors_origins != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix=settings.api_prefix)
