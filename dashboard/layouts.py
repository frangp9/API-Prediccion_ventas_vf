from __future__ import annotations

from dash import dash_table, dcc, html


COLORS = {
    "bg": "#1f2329",
    "bg_2": "#2b3037",
    "panel": "#343a42",
    "panel_2": "#404751",
    "panel_3": "#272c33",
    "text": "#f5f2eb",
    "muted": "#b8b1a4",
    "line": "#555c66",
    "accent": "#f97316",
    "accent_2": "#facc15",
    "accent_soft": "#fff2cc",
    "green": "#84cc16",
    "red": "#fb7185",
}


def build_layout(categories: list[str]) -> html.Div:
    """Build the polished gray, orange and yellow dashboard layout."""

    return html.Div(
        style={
            "background": f"linear-gradient(135deg, {COLORS['bg']} 0%, #171a1f 100%)",
            "minHeight": "100vh",
            "color": COLORS["text"],
            "fontFamily": "Arial, Helvetica, sans-serif",
        },
        children=[
            _hero_header(),
            html.Main(
                style={"maxWidth": "1380px", "margin": "0 auto", "padding": "22px 28px 34px"},
                children=[
                    _controls(categories),
                    html.Div(id="kpi-container", style=_kpi_grid_style()),
                    _featured_card(
                        "Prediccion futura vs historico reciente",
                        "Grafico principal para revisar el comportamiento mensual por categoria.",
                        dcc.Graph(id="history-forecast-chart", style={"height": "520px"}),
                    ),
                    html.Div(
                        style=_grid_style(),
                        children=[
                            _card("Comparacion de categorias", dcc.Graph(id="category-bar-chart")),
                            _card("MAPE por categoria", dcc.Graph(id="mape-chart")),
                        ],
                    ),
                    html.Div(
                        style=_grid_style(),
                        children=[
                            _card("MAE por categoria", dcc.Graph(id="mae-chart")),
                            _card("Detalle EDA - resumen por categoria", _data_table("eda-category-table")),
                        ],
                    ),
                    _card("Detalle EDA - medidas de tendencia central", _data_table("eda-measures-table")),
                    _card(
                        "Predicciones futuras",
                        html.Div(
                            children=[
                                html.Button(
                                    "Exportar a Excel",
                                    id="download-button",
                                    n_clicks=0,
                                    style=_button_style(),
                                ),
                                dcc.Download(id="download-excel"),
                                dash_table.DataTable(
                                    id="predictions-table",
                                    page_size=12,
                                    sort_action="native",
                                    filter_action="native",
                                    style_table={"overflowX": "auto", "marginTop": "14px"},
                                    style_header=_table_header_style(),
                                    style_cell=_table_cell_style(),
                                ),
                            ]
                        ),
                    ),
                    dcc.Store(id="predictions-store"),
                ],
            ),
        ],
    )


def _hero_header() -> html.Header:
    return html.Header(
        style={
            "padding": "28px 32px",
            "borderBottom": f"1px solid {COLORS['line']}",
            "background": f"linear-gradient(90deg, {COLORS['panel_3']} 0%, {COLORS['panel']} 62%, #6b3d12 100%)",
        },
        children=[
            html.Div(
                style={"maxWidth": "1380px", "margin": "0 auto"},
                children=[
                    html.Div(
                        "LSTM Ventas Farma",
                        style={
                            "display": "inline-block",
                            "padding": "6px 10px",
                            "borderRadius": "999px",
                            "backgroundColor": "rgba(250, 204, 21, 0.14)",
                            "color": COLORS["accent_2"],
                            "fontWeight": "700",
                            "fontSize": "12px",
                            "letterSpacing": "0.4px",
                        },
                    ),
                    html.H1(
                        "Inteligencia Comercial Predictiva",
                        style={"margin": "12px 0 6px", "fontSize": "34px", "lineHeight": "1.1"},
                    ),
                    html.P(
                        "Dashboard ejecutivo para ventas mensuales por categoria: Gel, Inyectables y Tabletas.",
                        style={"color": COLORS["muted"], "margin": 0, "fontSize": "15px"},
                    ),
                ],
            )
        ],
    )


def _controls(categories: list[str]) -> html.Div:
    return html.Div(
        style={
            "display": "flex",
            "gap": "14px",
            "alignItems": "end",
            "flexWrap": "wrap",
            "marginBottom": "18px",
            "padding": "16px",
            "backgroundColor": COLORS["panel_3"],
            "border": f"1px solid {COLORS['line']}",
            "borderRadius": "8px",
        },
        children=[
            html.Div(
                children=[
                    html.Label("Categoria", style=_label_style()),
                    dcc.Dropdown(
                        id="category-filter",
                        options=[{"label": category, "value": category} for category in categories],
                        value=categories,
                        multi=True,
                        style={"minWidth": "300px", "color": "#1f2329"},
                    ),
                ]
            ),
            html.Div(
                children=[
                    html.Label("Meses a predecir", style=_label_style()),
                    dcc.Input(
                        id="months-input",
                        type="number",
                        min=1,
                        max=36,
                        step=1,
                        value=6,
                        style={
                            "height": "38px",
                            "width": "160px",
                            "borderRadius": "8px",
                            "border": f"1px solid {COLORS['line']}",
                            "padding": "0 10px",
                        },
                    ),
                ]
            ),
            html.Button("Actualizar prediccion", id="refresh-button", n_clicks=0, style=_button_style()),
        ],
    )


def _featured_card(title: str, subtitle: str, child) -> html.Div:
    return html.Div(
        style={
            "background": f"linear-gradient(180deg, {COLORS['panel']} 0%, {COLORS['panel_3']} 100%)",
            "border": f"1px solid {COLORS['accent']}",
            "borderRadius": "8px",
            "padding": "18px",
            "marginBottom": "16px",
            "boxShadow": "0 18px 40px rgba(0,0,0,.25)",
        },
        children=[
            html.Div(
                style={"display": "flex", "justifyContent": "space-between", "gap": "16px", "flexWrap": "wrap"},
                children=[
                    html.Div(
                        children=[
                            html.H2(title, style={"fontSize": "22px", "margin": "0 0 4px"}),
                            html.P(subtitle, style={"color": COLORS["muted"], "margin": "0 0 12px"}),
                        ]
                    ),
                    html.Div(
                        "Grafico protagonista",
                        style={
                            "height": "30px",
                            "padding": "7px 10px",
                            "borderRadius": "8px",
                            "backgroundColor": "rgba(249, 115, 22, .15)",
                            "color": COLORS["accent_2"],
                            "fontWeight": "700",
                            "fontSize": "12px",
                        },
                    ),
                ],
            ),
            child,
        ],
    )


def _card(title: str, child) -> html.Div:
    return html.Div(
        style={
            "backgroundColor": COLORS["panel"],
            "border": f"1px solid {COLORS['line']}",
            "borderRadius": "8px",
            "padding": "16px",
            "marginBottom": "16px",
            "boxShadow": "0 10px 24px rgba(0,0,0,.18)",
        },
        children=[
            html.H2(title, style={"fontSize": "18px", "marginTop": 0}),
            child,
        ],
    )


def _grid_style() -> dict:
    return {
        "display": "grid",
        "gridTemplateColumns": "repeat(auto-fit, minmax(420px, 1fr))",
        "gap": "16px",
    }


def _kpi_grid_style() -> dict:
    return {
        "display": "grid",
        "gridTemplateColumns": "repeat(auto-fit, minmax(220px, 1fr))",
        "gap": "16px",
        "marginBottom": "16px",
    }


def _button_style() -> dict:
    return {
        "height": "40px",
        "border": "0",
        "borderRadius": "8px",
        "padding": "0 16px",
        "background": f"linear-gradient(90deg, {COLORS['accent']} 0%, {COLORS['accent_2']} 100%)",
        "color": "#1f2329",
        "fontWeight": "800",
        "cursor": "pointer",
    }


def _label_style() -> dict:
    return {"display": "block", "color": COLORS["muted"], "fontSize": "12px", "marginBottom": "5px"}


def _table_header_style() -> dict:
    return {
        "backgroundColor": COLORS["panel_2"],
        "color": COLORS["accent_2"],
        "fontWeight": "bold",
        "border": f"1px solid {COLORS['line']}",
    }


def _table_cell_style() -> dict:
    return {
        "backgroundColor": COLORS["panel"],
        "color": COLORS["text"],
        "border": f"1px solid {COLORS['line']}",
        "padding": "9px",
        "fontFamily": "Arial",
        "fontSize": "13px",
    }


def _data_table(table_id: str) -> dash_table.DataTable:
    return dash_table.DataTable(
        id=table_id,
        page_size=8,
        sort_action="native",
        filter_action="native",
        style_table={"overflowX": "auto"},
        style_header=_table_header_style(),
        style_cell=_table_cell_style(),
    )
