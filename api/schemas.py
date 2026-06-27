from datetime import date
from typing import List

from pydantic import BaseModel, Field


class HistoricalPoint(BaseModel):
    """Historical monthly value used by the LSTM window."""

    fecha: date = Field(..., examples=["2026-01-01"])
    venta: float = Field(..., ge=0, examples=[85000.0])


class PredictionRequest(BaseModel):
    """Request for one category forecast."""

    categoria: str = Field(..., examples=["Tabletas"])
    history: List[HistoricalPoint]
    months: int = Field(12, ge=1, le=36, examples=[12])


class MultiplePredictionRequest(BaseModel):
    """Request for several category forecasts."""

    items: List[PredictionRequest]


class PredictionItem(BaseModel):
    """One future forecast point."""

    categoria: str
    fecha_futura: date
    ventas_proyectadas: float


class PredictionResponse(BaseModel):
    """Prediction response returned by REST endpoints."""

    categoria: str
    window_size: int
    predictions: List[PredictionItem]


class MultiplePredictionResponse(BaseModel):
    """Multiple category prediction response."""

    results: List[PredictionResponse]


class HealthResponse(BaseModel):
    """Runtime health payload."""

    status: str
    model_loaded: bool
    model_base_dir: str
    categories: list[str]
    artifacts_per_category: dict[str, list[str]]


class ErrorResponse(BaseModel):
    """HTTP error response."""

    detail: str
