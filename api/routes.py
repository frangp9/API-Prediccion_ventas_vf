from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status

from api.schemas import (
    HealthResponse,
    MultiplePredictionRequest,
    MultiplePredictionResponse,
    PredictionRequest,
    PredictionResponse,
)
from app.exceptions import PredictionError, ValidationError
from services.predictor import Predictor

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Predictive Intelligence"])


def get_predictor(request: Request) -> Predictor:
    """Resolve singleton predictor from FastAPI application state."""

    return request.app.state.predictor


@router.get("/", summary="Server status")
def root() -> dict[str, str]:
    """Return basic API status."""

    return {
        "status": "running",
        "service": "Inteligencia Comercial Predictiva",
        "docs": "/docs",
        "dashboard": "/dashboard/",
    }


@router.get("/health", response_model=HealthResponse, summary="Model health")
def health(predictor: Predictor = Depends(get_predictor)) -> HealthResponse:
    """Verify that model artifacts were loaded in memory."""

    predictor.load_model()
    assert predictor.registry is not None
    return HealthResponse(
        status="healthy",
        model_loaded=True,
        model_base_dir=str(predictor.loader.model_base_dir),
        categories=predictor.registry.categories,
        artifacts_per_category={
            category: ["model.keras", "scaler.pkl", "config.json"]
            for category in predictor.registry.categories
        },
    )


@router.post("/predict", response_model=PredictionResponse, summary="Predict one category")
def predict(
    payload: PredictionRequest,
    predictor: Predictor = Depends(get_predictor),
) -> PredictionResponse:
    """Forecast future monthly sales for a single category."""

    try:
        frame = predictor.predict_future(
            category=payload.categoria,
            history=[item.model_dump() for item in payload.history],
            months=payload.months,
        )
        assert predictor.preprocessor is not None
        return PredictionResponse(
            categoria=payload.categoria,
            window_size=predictor.window_size_for_category(payload.categoria),
            predictions=[
                {
                    "categoria": row["categoria"],
                    "fecha_futura": row["fecha_futura"].date(),
                    "ventas_proyectadas": round(float(row["ventas_proyectadas"]), 2),
                }
                for row in frame.to_dict(orient="records")
            ],
        )
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except PredictionError as exc:
        logger.exception("Prediction request failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Unexpected prediction request failure")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error: {exc.__class__.__name__}: {exc}",
        ) from exc


@router.post(
    "/predict-multiple",
    response_model=MultiplePredictionResponse,
    summary="Predict multiple categories",
)
def predict_multiple(
    payload: MultiplePredictionRequest,
    predictor: Predictor = Depends(get_predictor),
) -> MultiplePredictionResponse:
    """Forecast future monthly sales for multiple categories."""

    results = [predict(item, predictor) for item in payload.items]
    return MultiplePredictionResponse(results=results)
