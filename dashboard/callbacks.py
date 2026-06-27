from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, State, dcc, html

from dashboard.layouts import COLORS
from services.analytics import AnalyticsService
from services.predictor import Predictor


def register_callbacks(dash_app, predictor: Predictor, analytics: AnalyticsService) -> None:
    """Register all dashboard callbacks."""

    @dash_app.callback(
        Output("predictions-store", "data"),
        Output("kpi-container", "children"),
        Output("history-forecast-chart", "figure"),
        Output("category-bar-chart", "figure"),
        Output("mape-chart", "figure"),
        Output("mae-chart", "figure"),
        Output("eda-category-table", "data"),
        Output("eda-category-table", "columns"),
        Output("eda-measures-table", "data"),
        Output("eda-measures-table", "columns"),
        Output("predictions-table", "data"),
        Output("predictions-table", "columns"),
        Input("refresh-button", "n_clicks"),
        State("category-filter", "value"),
        State("months-input", "value"),
    )
    def refresh_dashboard(_, categories, months):
        selected = categories or predictor.categories
        months = int(months or 12)
        historical = _exclude_incomplete_latest_month(analytics.monthly_sales())
        summary = analytics.category_summary()
        measures = analytics.numeric_measures()
        metrics = analytics.metrics()

        predictions = []
        for category in selected:
            history = predictor.build_history_from_dataset(analytics.data_path, category)
            forecast = predictor.predict_future(category, history, months)
            predictions.append(forecast)

        predictions_df = pd.concat(predictions, ignore_index=True)
        kpis = _build_kpis(predictions_df, historical, selected)
        history_figure = _history_forecast_figure(historical, predictions_df, selected)
        category_figure = _category_bar_figure(summary, selected)
        mape_figure = _metric_figure(metrics, selected, "mape", "MAPE por categoria", "%")
        mae_figure = _metric_figure(metrics, selected, "mae", "MAE por categoria", "ventas")
        summary_table = _table_payload(summary.round(2))
        measures_table = _table_payload(measures.round(2))

        table_df = predictions_df.copy()
        table_df["fecha_futura"] = table_df["fecha_futura"].dt.strftime("%Y-%m-%d")
        table_df["ventas_proyectadas"] = table_df["ventas_proyectadas"].round(2)
        prediction_table = _table_payload(table_df)
        data = table_df.to_dict("records")
        return (
            data,
            kpis,
            history_figure,
            category_figure,
            mape_figure,
            mae_figure,
            summary_table[0],
            summary_table[1],
            measures_table[0],
            measures_table[1],
            prediction_table[0],
            prediction_table[1],
        )

    @dash_app.callback(
        Output("download-excel", "data"),
        Input("download-button", "n_clicks"),
        State("predictions-store", "data"),
        prevent_initial_call=True,
    )
    def export_predictions(_, rows):
        frame = pd.DataFrame(rows or [])
        return dcc.send_data_frame(frame.to_excel, "predicciones_lstm.xlsx", index=False)


def _build_kpis(predictions: pd.DataFrame, historical: pd.DataFrame, categories: list[str]) -> list:
    projected_total = predictions["ventas_proyectadas"].sum()
    last_period = historical[historical["categoria"].isin(categories)].groupby("categoria").tail(1)
    future_by_category = predictions.groupby("categoria")["ventas_proyectadas"].mean()
    last_by_category = last_period.set_index("categoria")["ventas"].reindex(future_by_category.index)
    growth = ((future_by_category / last_by_category.replace(0, pd.NA)) - 1) * 100
    growth = growth.fillna(0)

    best_category = growth.idxmax() if not growth.empty else "-"
    worst_category = growth.idxmin() if not growth.empty else "-"
    expected_growth = growth.mean() if not growth.empty else 0

    cards = [
        ("Ventas proyectadas", f"{projected_total:,.0f}"),
        ("Crecimiento esperado", f"{expected_growth:,.2f}%"),
        ("Mayor crecimiento", best_category),
        ("Mayor caida", worst_category),
    ]
    return [
        html.Div(
            style={
                "background": f"linear-gradient(180deg, {COLORS['panel']} 0%, {COLORS['panel_3']} 100%)",
                "border": f"1px solid {COLORS['line']}",
                "borderRadius": "8px",
                "padding": "16px",
                "boxShadow": "0 10px 24px rgba(0,0,0,.18)",
            },
            children=[
                html.Div(label, style={"color": COLORS["muted"], "fontSize": "13px"}),
                html.Div(value, style={"fontSize": "26px", "fontWeight": "700", "marginTop": "8px"}),
            ],
        )
        for label, value in cards
    ]


def _history_forecast_figure(historical: pd.DataFrame, predictions: pd.DataFrame, categories: list[str]) -> go.Figure:
    fig = go.Figure()
    filtered_history = historical[historical["categoria"].isin(categories)]
    palette = _category_palette(categories)
    for category in categories:
        hist = filtered_history[filtered_history["categoria"] == category].tail(24)
        pred = predictions[predictions["categoria"] == category]
        color = palette[category]
        fig.add_trace(
            go.Scatter(
                x=hist["fecha"],
                y=hist["ventas"],
                mode="lines",
                name=f"Historico {category}",
                line={"color": "#9ca3af", "width": 2},
                opacity=0.55,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=pred["fecha_futura"],
                y=pred["ventas_proyectadas"],
                mode="lines+markers",
                name=f"Prediccion {category}",
                line={"dash": "dash", "color": color, "width": 4},
                marker={"size": 9, "color": color, "line": {"color": "#1f2329", "width": 1}},
            )
        )
    return _dark_figure(fig, "Historico vs prediccion futura")


def _category_bar_figure(summary: pd.DataFrame, categories: list[str]) -> go.Figure:
    filtered = summary[summary["categoria"].isin(categories)]
    fig = px.bar(
        filtered,
        x="categoria",
        y="ventas",
        color="categoria",
        text_auto=".2s",
        color_discrete_map=_category_palette(categories),
    )
    return _dark_figure(fig, "Comparacion de ventas por categoria")


def _metric_figure(metrics: pd.DataFrame, categories: list[str], column: str, title: str, suffix: str) -> go.Figure:
    if metrics.empty or column not in metrics.columns:
        fig = go.Figure()
        fig.add_annotation(
            text="Metricas no disponibles. Copia metrics_summary.csv exportado por el notebook.",
            showarrow=False,
            font={"color": COLORS["muted"], "size": 14},
        )
        return _dark_figure(fig, title)
    filtered = metrics[metrics["categoria"].isin(categories)]
    fig = px.bar(
        filtered,
        x="categoria",
        y=column,
        color="categoria",
        text_auto=".2f",
        color_discrete_map=_category_palette(categories),
    )
    fig.update_yaxes(title=suffix)
    return _dark_figure(fig, title)


def _dark_figure(fig: go.Figure, title: str) -> go.Figure:
    fig.update_layout(
        title=title,
        template="plotly_dark",
        paper_bgcolor=COLORS["panel"],
        plot_bgcolor=COLORS["panel_3"],
        font={"color": COLORS["text"]},
        margin={"l": 40, "r": 24, "t": 48, "b": 40},
        legend={"orientation": "h", "y": -0.2},
    )
    fig.update_xaxes(gridcolor=COLORS["line"], zerolinecolor=COLORS["line"])
    fig.update_yaxes(gridcolor=COLORS["line"], zerolinecolor=COLORS["line"])
    return fig


def _table_payload(frame: pd.DataFrame) -> tuple[list[dict], list[dict]]:
    data = frame.to_dict("records")
    columns = [{"name": column, "id": column} for column in frame.columns]
    return data, columns


def _category_palette(categories: list[str]) -> dict[str, str]:
    colors = [COLORS["accent"], COLORS["accent_2"], "#d1d5db", "#fb923c", "#fde68a"]
    return {category: colors[index % len(colors)] for index, category in enumerate(categories)}


def _exclude_incomplete_latest_month(frame: pd.DataFrame) -> pd.DataFrame:
    if frame.empty or "fecha" not in frame.columns:
        return frame
    result = frame.copy()
    result["fecha"] = pd.to_datetime(result["fecha"])
    latest_month = result["fecha"].max()
    if latest_month == pd.Timestamp("2026-06-01"):
        return result[result["fecha"] < latest_month].copy()
    return result
