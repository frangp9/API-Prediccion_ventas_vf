from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


class AnalyticsService:
    """EDA summaries inspired by the attached EDA notebook."""

    date_column = "Fecha_venta"
    period_column = "Periodo"
    category_column = "Categoria_producto"
    target_column = "Venta"

    def __init__(self, data_path: Path, model_base_dir: Path, metrics_path: Path) -> None:
        self.data_path = data_path
        self.model_base_dir = model_base_dir
        self.metrics_path = metrics_path

    def load_data(self) -> pd.DataFrame:
        """Load and normalize the transactional sales dataset."""

        frame = pd.read_csv(self.data_path)
        frame[self.date_column] = pd.to_datetime(frame[self.date_column], errors="coerce")
        frame[self.target_column] = pd.to_numeric(frame[self.target_column], errors="coerce")
        frame = frame.dropna(subset=[self.date_column, self.category_column, self.target_column])
        frame = self._exclude_incomplete_latest_month(frame)
        if self.period_column not in frame.columns:
            frame[self.period_column] = frame[self.date_column].dt.strftime("%Y-%m")
        return frame

    def _exclude_incomplete_latest_month(self, frame: pd.DataFrame) -> pd.DataFrame:
        max_date = frame[self.date_column].max()
        latest_month_start = max_date.to_period("M").to_timestamp()
        if max_date < latest_month_start + pd.offsets.MonthEnd(0):
            return frame[frame[self.date_column] < latest_month_start].copy()
        return frame

    def monthly_sales(self) -> pd.DataFrame:
        """Return total monthly sales by category."""

        frame = self.load_data()
        return (
            frame.groupby(
                [pd.Grouper(key=self.date_column, freq="MS"), self.category_column],
                as_index=False,
            )
            .agg(ventas=(self.target_column, "sum"))
            .rename(columns={self.date_column: "fecha", self.category_column: "categoria"})
        )

    def monthly_trend(self) -> pd.DataFrame:
        """Return EDA monthly trend: sales, quantity and transaction count."""

        frame = self.load_data()
        return (
            frame.groupby(pd.Grouper(key=self.date_column, freq="MS"), as_index=False)
            .agg(
                venta=(self.target_column, "sum"),
                cantidad=("Cantidad", "sum"),
                transacciones=(self.target_column, "count"),
            )
            .rename(columns={self.date_column: "fecha"})
        )

    def category_summary(self) -> pd.DataFrame:
        """Return EDA category summary used by the comparison bar chart."""

        frame = self.load_data()
        result = (
            frame.groupby(self.category_column, as_index=False)
            .agg(
                ventas=(self.target_column, "sum"),
                cantidad=("Cantidad", "sum"),
                margen=("Margen", "sum"),
                transacciones=(self.target_column, "count"),
                clientes=("NombreCliente", "nunique"),
                venta_media=(self.target_column, "mean"),
                venta_mediana=(self.target_column, "median"),
            )
            .rename(columns={self.category_column: "categoria"})
            .sort_values("ventas", ascending=False)
        )
        total = result["ventas"].sum()
        result["participacion"] = result["ventas"] / total * 100
        result["margen_pct"] = result["margen"] / result["ventas"] * 100
        return result

    def numeric_measures(self) -> pd.DataFrame:
        """Return central tendency measures from the EDA notebook."""

        frame = self.load_data()
        variables = [
            "Cantidad",
            "Venta",
            "Costo",
            "Margen",
            "Precio_unitario",
            "Afinidad_categoria",
            "Recurrencia_categoria",
            "Factor_crecimiento_ponderado",
            "Cobertura_mes",
            "Factor_estacional",
            "Prob_compra_categoria",
        ]
        available = [column for column in variables if column in frame.columns]
        measures = frame[available].agg(["mean", "median", "std", "min", "max"]).T
        return measures.rename(
            columns={
                "mean": "media",
                "median": "mediana",
                "std": "desv_std",
                "min": "minimo",
                "max": "maximo",
            }
        ).reset_index(names="variable")

    def metrics(self) -> pd.DataFrame:
        """Return MAE, RMSE and MAPE by category when exported by the notebook."""

        if self.metrics_path.exists():
            frame = pd.read_csv(self.metrics_path)
            return frame.rename(
                columns={
                    "Categoria_producto": "categoria",
                    "MAE": "mae",
                    "RMSE": "rmse",
                    "MAPE": "mape",
                }
            )

        rows = []
        for config_path in self.model_base_dir.glob("*/config.json"):
            config = json.loads(config_path.read_text(encoding="utf-8"))
            metrics = config.get("metricas", {})
            rows.append(
                {
                    "categoria": config.get("categoria", config_path.parent.name),
                    "mae": metrics.get("MAE"),
                    "rmse": metrics.get("RMSE"),
                    "mape": metrics.get("MAPE"),
                }
            )
        return pd.DataFrame(rows)
