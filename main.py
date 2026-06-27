from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.wsgi import WSGIMiddleware

from api.routes import router
from app.config import Settings, get_settings
from app.exceptions import ModelLoadError, PredictionError, ValidationError
from app.logging_config import configure_logging
from dashboard.dashboard import create_dashboard
from services.analytics import AnalyticsService
from services.model_loader import ModelLoader
from services.predictor import Predictor

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Application factory used by Uvicorn and tests."""

    settings = get_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        _initialize_services(app, settings)
        yield

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Plataforma web de Inteligencia Comercial Predictiva para desplegar "
            "un modelo LSTM TensorFlow/Keras de ventas futuras por categoria."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_exception_handler(ModelLoadError, _model_load_error_handler)
    app.add_exception_handler(PredictionError, _prediction_error_handler)
    app.add_exception_handler(ValidationError, _validation_error_handler)

    app.include_router(router, prefix=settings.api_prefix)
    return app


def _initialize_services(app: FastAPI, settings: Settings) -> None:
    loader = ModelLoader(model_base_dir=settings.model_base_dir)
    predictor = Predictor(loader)
    predictor.load_model()

    analytics = AnalyticsService(
        data_path=settings.data_path,
        model_base_dir=settings.model_base_dir,
        metrics_path=settings.metrics_path,
    )

    app.state.predictor = predictor
    app.state.analytics = analytics

    dash_app = create_dashboard(predictor=predictor, analytics=analytics)
    app.mount("/dashboard", WSGIMiddleware(dash_app.server))
    logger.info("Application initialized")


async def _model_load_error_handler(_: Request, exc: ModelLoadError) -> JSONResponse:
    return JSONResponse(status_code=500, content={"detail": str(exc)})


async def _prediction_error_handler(_: Request, exc: PredictionError) -> JSONResponse:
    return JSONResponse(status_code=500, content={"detail": str(exc)})


async def _validation_error_handler(_: Request, exc: ValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(exc)})


app = create_app()
