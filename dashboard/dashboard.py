from __future__ import annotations

from dash import Dash

from dashboard.callbacks import register_callbacks
from dashboard.layouts import build_layout
from services.analytics import AnalyticsService
from services.predictor import Predictor


def create_dashboard(
    predictor: Predictor,
    analytics: AnalyticsService,
    requests_pathname_prefix: str = "/dashboard/",
) -> Dash:
    """Create and configure the Plotly Dash application."""

    predictor.load_model()
    categories = predictor.categories

    dash_app = Dash(
        __name__,
        requests_pathname_prefix=requests_pathname_prefix,
        suppress_callback_exceptions=True,
        title="Inteligencia Comercial Predictiva",
    )
    dash_app.layout = build_layout(categories)
    register_callbacks(dash_app, predictor, analytics)
    return dash_app
