from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd

from app.exceptions import ValidationError


class TimeSeriesPreprocessor:
    """Reusable preprocessing for monthly category-specific LSTM models."""

    date_column = "Fecha_venta"
    category_column = "Categoria_producto"
    target_column = "Venta"

    def history_to_frame(self, category: str, history: Iterable[dict]) -> pd.DataFrame:
        """Convert API payload into a continuous monthly sales frame."""

        frame = pd.DataFrame(history)
        required = {"fecha", "venta"}
        if not required.issubset(frame.columns):
            raise ValidationError("History must include 'fecha' and 'venta' fields.")

        frame = frame.rename(columns={"fecha": self.date_column, "venta": self.target_column})
        frame[self.date_column] = pd.to_datetime(frame[self.date_column], errors="coerce")
        frame[self.target_column] = pd.to_numeric(frame[self.target_column], errors="coerce")
        frame = frame.dropna(subset=[self.date_column, self.target_column])
        if frame.empty:
            raise ValidationError("History does not contain valid observations.")

        frame[self.category_column] = category
        frame[self.date_column] = frame[self.date_column].dt.to_period("M").dt.to_timestamp()
        monthly = (
            frame.groupby(self.date_column, as_index=False)
            .agg({self.target_column: "sum", self.category_column: "first"})
            .sort_values(self.date_column)
        )
        return self.complete_monthly_index(monthly, category)

    def complete_monthly_index(self, frame: pd.DataFrame, category: str) -> pd.DataFrame:
        """Fill missing months with zero sales to keep sequence continuity."""

        date_index = pd.date_range(
            start=frame[self.date_column].min(),
            end=frame[self.date_column].max(),
            freq="MS",
        )
        completed = frame.set_index(self.date_column).reindex(date_index)
        completed[self.category_column] = category
        completed[self.target_column] = completed[self.target_column].fillna(0.0)
        completed.index.name = self.date_column
        return completed.reset_index()

    @staticmethod
    def _scaler_input_name(scaler) -> str:
        """Return the feature name used when fitting the sklearn scaler."""

        feature_names = getattr(scaler, "feature_names_in_", None)
        if feature_names is not None and len(feature_names) > 0:
            return str(feature_names[0])
        return "Venta_model"

    def build_features(self, frame: pd.DataFrame, scaler, feature_columns: list[str]) -> pd.DataFrame:
        """Build features in the exact order exported by the notebook config."""

        result = frame.copy()
        result["Mes"] = result[self.date_column].dt.month
        result["Trimestre"] = result[self.date_column].dt.quarter
        scaler_input_name = self._scaler_input_name(scaler)
        scaler_input = result[[self.target_column]].rename(columns={self.target_column: scaler_input_name})
        result["Venta_scaled"] = scaler.transform(scaler_input)
        result["Mes_sin"] = np.sin(2 * np.pi * result["Mes"] / 12)
        result["Mes_cos"] = np.cos(2 * np.pi * result["Mes"] / 12)
        result["Trimestre_sin"] = np.sin(2 * np.pi * result["Trimestre"] / 4)
        result["Trimestre_cos"] = np.cos(2 * np.pi * result["Trimestre"] / 4)

        missing_features = [column for column in feature_columns if column not in result.columns]
        if missing_features:
            raise ValidationError(f"Missing generated features: {missing_features}")

        return result

    @staticmethod
    def last_window(feature_frame: pd.DataFrame, feature_columns: list[str], window_size: int) -> np.ndarray:
        """Return the last LSTM window."""

        if len(feature_frame) < window_size:
            raise ValidationError(
                f"At least {window_size} monthly observations are required. "
                f"Received {len(feature_frame)}."
            )
        values = feature_frame[feature_columns].tail(window_size).values.astype(float)
        return values.reshape(1, window_size, len(feature_columns))

    @staticmethod
    def calendar_features_for_date(date: pd.Timestamp) -> np.ndarray:
        """Return monthly and quarterly cyclical features."""

        timestamp = pd.Timestamp(date)
        month_number = timestamp.month
        quarter_number = timestamp.quarter
        return np.array(
            [
                np.sin(2 * np.pi * month_number / 12),
                np.cos(2 * np.pi * month_number / 12),
                np.sin(2 * np.pi * quarter_number / 4),
                np.cos(2 * np.pi * quarter_number / 4),
            ],
            dtype=float,
        )

    def next_feature_row(
        self,
        predicted_scaled: float,
        next_date: pd.Timestamp,
        feature_columns: list[str],
    ) -> np.ndarray:
        """Build recursive inference row according to exported feature order."""

        calendar = self.calendar_features_for_date(next_date)
        values_by_name = {
            "Venta_scaled": float(predicted_scaled),
            "Mes_sin": float(calendar[0]),
            "Mes_cos": float(calendar[1]),
            "Trimestre_sin": float(calendar[2]),
            "Trimestre_cos": float(calendar[3]),
        }
        return np.array([values_by_name.get(column, 0.0) for column in feature_columns], dtype=float)

