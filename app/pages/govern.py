"""Governance — per-function detail page (Sprint 3)."""

import dash
import dash_bootstrap_components as dbc
from dash import html

dash.register_page(__name__, path="/govern", title="Govern — CISO Cockpit")

layout = html.Div(
    dbc.Container(
        [
            html.Div(style={"height": "5px", "backgroundColor": "#6f42c1",
                            "borderRadius": "3px", "marginBottom": "24px"}),
            html.H4("Govern", style={"fontWeight": 700}),
            html.P("Detailed drill-down view — Sprint 3.", style={"color": "#6c757d"}),
            html.Hr(),
            dbc.Row([
                dbc.Col([
                    html.H6("Domains covered", style={"fontWeight": 600}),
                    html.Ul([html.Li("Governance & Policy"), html.Li("Third-Party Risk")]),
                ], md=4),
                dbc.Col([
                    html.H6("KPIs in scope", style={"fontWeight": 600}),
                    html.Ul([html.Li(html.Code(k, style={"fontSize": "0.82rem"})) for k in [
                        "policy_freshness_pct", "exception_backlog_count",
                        "vendor_attestation_freshness_pct", "high_risk_vendor_count",
                        "residual_risk_score",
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
