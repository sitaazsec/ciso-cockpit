"""Detect — per-function detail page (Sprint 3)."""

import dash
import dash_bootstrap_components as dbc
from dash import html

dash.register_page(__name__, path="/detect", title="Detect — CISO Cockpit")

layout = html.Div(
    dbc.Container(
        [
            html.Div(style={"height": "5px", "backgroundColor": "#fd7e14",
                            "borderRadius": "3px", "marginBottom": "24px"}),
            html.H4("Detect", style={"fontWeight": 700}),
            html.P("Detailed drill-down view — Sprint 3.", style={"color": "#6c757d"}),
            html.Hr(),
            dbc.Row([
                dbc.Col([
                    html.H6("Domains covered", style={"fontWeight": 600}),
                    html.Ul([html.Li("Threat Detection")]),
                ], md=4),
                dbc.Col([
                    html.H6("KPIs in scope", style={"fontWeight": 600}),
                    html.Ul([html.Li(html.Code(k, style={"fontSize": "0.82rem"})) for k in [
                        "mttd_hours", "alert_volume_count", "false_positive_rate_pct",
                    ]]),
                ], md=8),
            ]),
            dbc.Alert(
                "Per-domain trend charts, BU breakdowns, and target-vs-actual drill-downs coming in Sprint 3.",
                color="light", style={"fontSize": "0.85rem", "marginTop": "16px"},
            ),
            dbc.Button("← Back to Overview", href="/", color="secondary",
                       outline=True, size="sm", className="mt-2"),
        ],
        fluid=True, style={"paddingTop": "28px"},
    ),
    style={"backgroundColor": "#f8f9fa", "minHeight": "100vh"},
)
