from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

from app.exceptions import PredictionError, ValidationError
from services.model_loader import CategoryArtifacts, ModelLoader, ModelRegistry
from services.preprocessing import TimeSeriesPreprocessor

logger = logging.getLogger(__name__)


class Predictor:
    """Prediction service for category-specific monthly LSTM models."""

    def __init__(self, loader: ModelLoader) -> None:
        self.loader = loader
        self.registry: ModelRegistry | None = None
        self.preprocessor = TimeSeriesPreprocessor()

    def load_model(self) -> None:
        """Load every category model once at application startup."""

        self.registry = self.loader.load()

    @property
    def categories(self) -> list[str]:
        if self.registry is None:
            self.load_model()
        assert self.registry is not None
        return self.registry.categories

    def window_size_for_category(self, category: str) -> int:
        """Return the exported window size for a category model."""

        return self._window_size(self._get_artifacts(category))

    def prepare_input(self, category: str, history: Iterable[dict]) -> tuple[CategoryArtifacts, pd.DataFrame, np.ndarray]:
        """Validate, preprocess and reshape the selected category input."""

        artifacts = self._get_artifacts(category)
        feature_columns = self._feature_columns(artifacts)
        window_size = self._window_size(artifacts)

        frame = self.preprocessor.history_to_frame(category, history)
        feature_frame = self.preprocessor.build_features(frame, artifacts.scaler, feature_columns)
        window = self.preprocessor.last_window(feature_frame, feature_columns, window_size)
        return artifacts, feature_frame, window

    def predict(self, category: str, history: Iterable[dict]) -> float:
        """Predict the next month for one category."""

        artifacts, _, window = self.prepare_input(category, history)
        try:
            prediction_scaled = float(artifacts.model.predict(window, verbose=0)[0, 0])
            return self.inverse_scaling(artifacts, [prediction_scaled])[0]
        except Exception as exc:
            logger.exception("Single prediction failed")
            raise PredictionError(str(exc)) from exc

    def predict_future(self, category: str, history: Iterable[dict], months: int) -> pd.DataFrame:
        """Predict future months recursively for one category."""

        artifacts, feature_frame, current_window = self.prepare_input(category, history)
        feature_columns = self._feature_columns(artifacts)
        window_size = self._window_size(artifacts)
        last_date = feature_frame[self.preprocessor.date_column].max()
        predictions_scaled: list[float] = []

        try:
            for next_date in pd.date_range(
                start=last_date + pd.DateOffset(months=1),
                periods=months,
                freq="MS",
            ):
                prediction_scaled = float(artifacts.model.predict(current_window, verbose=0)[0, 0])
                predictions_scaled.append(prediction_scaled)
                next_features = self.preprocessor.next_feature_row(
                    prediction_scaled,
                    next_date,
                    feature_columns,
                )
                current_window = np.append(
                    current_window[:, 1:, :],
                    next_features.reshape(1, 1, len(feature_columns)),
                    axis=1,
                )
                current_window = current_window.reshape(1, window_size, len(feature_columns))
        except Exception as exc:
            logger.exception("Future prediction failed")
            raise PredictionError(str(exc)) from exc

        predictions = self.inverse_scaling(artifacts, predictions_scaled)
        future_dates = pd.date_range(
            start=last_date + pd.DateOffset(months=1),
            periods=months,
            freq="MS",
        )
        return pd.DataFrame(
            {
                "categoria": category,
                "fecha_futura": future_dates,
                "ventas_proyectadas": np.maximum(predictions, 0.0),
            }
        )

    @staticmethod
    def inverse_scaling(artifacts: CategoryArtifacts, values: Iterable[float]) -> np.ndarray:
        """Apply the category-specific scaler inverse transform."""

        array = np.array(list(values), dtype=float).reshape(-1, 1)
        return artifacts.scaler.inverse_transform(array).ravel()

    def build_history_from_dataset(self, data_path: Path, category: str) -> list[dict]:
        """Build API-compatible monthly history from the packaged transactional dataset."""

        raw = pd.read_csv(data_path)
        raw[self.preprocessor.date_column] = pd.to_datetime(
            raw[self.preprocessor.date_column],
            errors="coerce",
        ).dt.floor("D")
        raw = raw[raw[self.preprocessor.category_column] == category].copy()
        if raw.empty:
            raise ValidationError(f"No historical rows found for category '{category}'.")

        # Match notebook behavior: exclude incomplete latest month.
        max_date = raw[self.preprocessor.date_column].max()
        latest_month_start = max_date.to_period("M").to_timestamp()
        if max_date < latest_month_start + pd.offsets.MonthEnd(0):
            raw = raw[raw[self.preprocessor.date_column] < latest_month_start].copy()

        monthly = (
            raw.groupby(pd.Grouper(key=self.preprocessor.date_column, freq="MS"))
            .agg(venta=(self.preprocessor.target_column, "sum"))
            .reset_index()
            .rename(columns={self.preprocessor.date_column: "fecha"})
        )
        monthly["fecha"] = monthly["fecha"].dt.strftime("%Y-%m-%d")
        return monthly.to_dict(orient="records")

    def _get_artifacts(self, category: str) -> CategoryArtifacts:
        if self.registry is None:
            self.load_model()
        assert self.registry is not None
        return self.registry.get(category)

    @staticmethod
    def _feature_columns(artifacts: CategoryArtifacts) -> list[str]:
        return list(artifacts.config.get("columnas_usadas", ["Venta_scaled"]))

    @staticmethod
    def _window_size(artifacts: CategoryArtifacts) -> int:
        return int(artifacts.config.get("window_size", 6))
