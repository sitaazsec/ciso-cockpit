"""Protect — per-function detail page (Sprint 3)."""

import dash
import dash_bootstrap_components as dbc
from dash import html

dash.register_page(__name__, path="/protect", title="Protect — CISO Cockpit")

layout = html.Div(
    dbc.Container(
        [
            html.Div(style={"height": "5px", "backgroundColor": "#198754",
                            "borderRadius": "3px", "marginBottom": "24px"}),
            html.H4("Protect", style={"fontWeight": 700}),
            html.P("Detailed drill-down view — Sprint 3.", style={"color": "#6c757d"}),
            html.Hr(),
            dbc.Row([
                dbc.Col([
                    html.H6("Domains covered", style={"fontWeight": 600}),
                    html.Ul([
                        html.Li("Identity & Access"),
                        html.Li("Vulnerability Management"),
                        html.Li("Endpoint Security"),
                        html.Li("Data Protection"),
                        html.Li("Human Risk & Awareness"),
                    ]),
                ], md=4),
                dbc.Col([
                    html.H6("KPIs in scope", style={"fontWeight": 600}),
                    html.Ul([html.Li(html.Code(k, style={"fontSize": "0.82rem"})) for k in [
                        "mfa_coverage_pct", "privileged_account_hygiene_pct", "orphaned_accounts_count",
                        "kev_exposure_count", "p1_sla_attainment_pct", "vuln_mttr_days",
                        "edr_coverage_pct", "agent_health_pct", "isolation_count",
                        "dlp_events_count", "encryption_coverage_pct", "dsar_turnaround_days",
                        "phish_click_rate_pct", "phish_report_rate_pct", "security_training_completion_pct",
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
