"""
Overview page — the CISO Cockpit landing page.

Twelve KPI cards across the four NIST CSF 2.0 function groupings, a live
5×5 risk heatmap, a 24-month trend chart with RAG threshold bands, and a
BU filter that drives all three visualisations from a single dropdown.

NIST CSF tab behaviour: selecting a function tab filters the card grid to
only the domains within that function. A "View details →" link on each card
navigates to the per-function detail page (Sprint 3).
"""

from __future__ import annotations

import dash
from dash import Input, Output, State, dcc, html
import dash_bootstrap_components as dbc

from app.components.heatmap import build_configure_modal, build_heatmap_figure
from app.components.kpi_card import build_kpi_card
from app.components.trend import build_trend_figure
from app.services.kpi_service import (
    CSF_FUNCTION_MAP,
    DOMAIN_ORDER,
    get_all_risks,
    get_last_refresh_date,
    get_latest_hero_metrics,
    get_sparkline_data,
    load_risk_matrix_config,
    save_risk_matrix_colors,
)

dash.register_page(__name__, path="/", title="Overview — CISO Cockpit")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# NIST CSF tab → featured metric shown in the trend chart
_TAB_TREND_METRIC: dict[str, str] = {
    "All":      "mttr_hours",          # post-incident story most compelling
    "Govern":   "policy_freshness_pct",
    "Identify": "asset_coverage_pct",
    "Protect":  "mfa_coverage_pct",
    "Detect":   "mttd_hours",
    "Respond":  "mttr_hours",
    "Recover":  "rto_attainment_pct",
}

_BU_OPTIONS = [{"label": "All Business Units", "value": "All"}] + [
    {"label": bu, "value": bu}
    for bu in [
        "Corporate", "Engineering", "Technology", "Finance",
        "Sales", "Operations", "Supply Chain", "Legal",
    ]
]

_CSF_TABS = ["All", "Govern", "Identify", "Protect", "Detect", "Respond", "Recover"]

# CSF function accent colors for the sub-nav pills
_CSF_COLORS: dict[str, str] = {
    "All":      "#6c757d",
    "Govern":   "#6f42c1",
    "Identify": "#0d6efd",
    "Protect":  "#198754",
    "Detect":   "#fd7e14",
    "Respond":  "#dc3545",
    "Recover":  "#20c997",
}

# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------

_default_cfg = load_risk_matrix_config()
_default_colors = _default_cfg.get("level_colors", {})


layout = html.Div(
    [
        # ── Modal (rendered outside the container so it can overlay the page) ──
        build_configure_modal(_default_colors),

        dbc.Container(
            [
                # ── Page heading + BU filter ──────────────────────────────────
                dbc.Row(
                    [
                        dbc.Col(
                            [
                                html.H5(
                                    "Security Posture Overview",
                                    style={"fontWeight": 700, "marginBottom": "2px"},
                                ),
                                html.Small(
                                    "Org-wide · NIST CSF 2.0 alignment",
                                    style={"color": "#6c757d"},
                                ),
                            ],
                            xs=12,
                            sm=7,
                        ),
                        dbc.Col(
                            dcc.Dropdown(
                                id="bu-filter",
                                options=_BU_OPTIONS,
                                value="All",
                                clearable=False,
                                searchable=False,
                                style={"fontSize": "0.85rem"},
                            ),
                            xs=12,
                            sm=4,
                            lg=3,
                            className="mt-2 mt-sm-0 ms-sm-auto",
                        ),
                    ],
                    className="mb-3 align-items-center",
                ),

                # ── NIST CSF function tabs ────────────────────────────────────
                dbc.Row(
                    dbc.Col(
                        dbc.Tabs(
                            [
                                dbc.Tab(
                                    label=tab,
                                    tab_id=tab,
                                    label_style={
                                        "fontSize": "0.80rem",
                                        "fontWeight": 600,
                                        "color": _CSF_COLORS.get(tab, "#6c757d"),
                                        "padding": "6px 14px",
                                    },
                                    active_label_style={
                                        "color": _CSF_COLORS.get(tab, "#6c757d"),
                                        "borderBottomColor": _CSF_COLORS.get(tab, "#6c757d"),
                                    },
                                )
                                for tab in _CSF_TABS
                            ],
                            id="csf-tabs",
                            active_tab="All",
                            style={"borderBottom": "1px solid #dee2e6"},
                        ),
                    ),
                    className="mb-4",
                ),

                # ── KPI card grid — filled by callback ───────────────────────
                html.Div(id="kpi-grid", className="mb-4"),

                # ── Bottom row: heatmap + trend chart ────────────────────────
                dbc.Row(
                    [
                        # Risk heatmap
                        dbc.Col(
                            [
                                dbc.Row(
                                    [
                                        dbc.Col(
                                            html.Span(
                                                "Enterprise Risk Register",
                                                style={
                                                    "fontWeight": 600,
                                                    "fontSize": "0.85rem",
                                                },
                                            ),
                                            width="auto",
                                        ),
                                        dbc.Col(
                                            dbc.Button(
                                                "⚙ Configure",
                                                id="configure-matrix-btn",
                                                color="light",
                                                size="sm",
                                                style={"fontSize": "0.72rem"},
                                            ),
                                            width="auto",
                                            className="ms-auto",
                                        ),
                                    ],
                                    className="mb-2 align-items-center g-0",
                                ),
                                dcc.Graph(
                                    id="risk-heatmap",
                                    config={"displayModeBar": False},
                                    style={"height": "320px"},
                                    responsive=True,
                                ),
                                # Numbered risk legend below heatmap
                                html.Div(id="risk-legend", className="mt-1"),
                            ],
                            xs=12,
                            md=5,
                        ),

                        # Trend chart
                        dbc.Col(
                            [
                                dcc.Graph(
                                    id="trend-chart",
                                    config={"displayModeBar": False},
                                    style={"height": "340px"},
                                    responsive=True,
                                ),
                            ],
                            xs=12,
                            md=7,
                            className="mt-3 mt-md-0",
                        ),
                    ],
                    className="mb-2",
                ),

                # ── Footer ────────────────────────────────────────────────────
                dbc.Row(
                    dbc.Col(
                        html.Small(
                            id="footer-refresh",
                            style={"color": "#adb5bd"},
                        ),
                    ),
                    className="py-2 border-top",
                ),
            ],
            fluid=True,
            style={"paddingTop": "20px"},
        ),
    ],
    style={"backgroundColor": "#f8f9fa", "minHeight": "100vh"},
)


# ---------------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------------


@dash.callback(
    Output("kpi-grid", "children"),
    Input("csf-tabs", "active_tab"),
    Input("bu-filter", "value"),
)
def update_kpi_grid(active_tab: str, bu_filter: str):
    """Rebuild the card grid whenever the tab or BU filter changes."""
    tab = active_tab or "All"
    visible_domains = DOMAIN_ORDER if tab == "All" else CSF_FUNCTION_MAP.get(tab, [])

    hero_metrics = get_latest_hero_metrics(bu_filter)
    metric_map = {r.domain: r for r in hero_metrics}

    cards = []
    for domain in visible_domains:
        if domain not in metric_map:
            continue
        row = metric_map[domain]
        sparkline = get_sparkline_data(row.metric_name, bu_filter, months=12)
        cards.append(
            dbc.Col(
                build_kpi_card(row, sparkline),
                xs=12,
                sm=6,
                md=4,
                lg=3,
                className="mb-3",
            )
        )

    if not cards:
        return html.P("No data for this filter.", style={"color": "#6c757d"})

    return dbc.Row(cards, className="g-3")


@dash.callback(
    Output("trend-chart", "figure"),
    Input("csf-tabs", "active_tab"),
    Input("bu-filter", "value"),
)
def update_trend_chart(active_tab: str, bu_filter: str):
    """Show the featured metric trend for the selected NIST function."""
    tab         = active_tab or "All"
    metric_name = _TAB_TREND_METRIC.get(tab, "mttr_hours")
    bu_label    = bu_filter if (bu_filter and bu_filter != "All") else "All Business Units"

    hero_rows = {r.metric_name: r for r in get_latest_hero_metrics(bu_filter)}
    ref_row   = hero_rows.get(metric_name)
    target    = ref_row.target if ref_row else 0.0
    unit      = ref_row.unit   if ref_row else ""

    sparkline = get_sparkline_data(metric_name, bu_filter, months=24)
    return build_trend_figure(sparkline, metric_name, target, unit, bu_label)


@dash.callback(
    Output("risk-heatmap", "figure"),
    Output("risk-legend", "children"),
    Input("risk-matrix-store", "data"),
)
def update_heatmap(matrix_config: dict):
    """Re-render the heatmap whenever the risk matrix config store changes."""
    config = matrix_config or load_risk_matrix_config()
    risks  = get_all_risks()
    fig    = build_heatmap_figure(config, risks)

    # Numbered legend — maps dot numbers to risk names
    legend_items = []
    for i, r in enumerate(risks):
        level_color = config.get("level_colors", {}).get(r.risk_level, "#6c757d")
        legend_items.append(
            html.Div(
                [
                    html.Span(
                        str(i + 1),
                        style={
                            "display": "inline-block",
                            "width": "18px",
                            "height": "18px",
                            "borderRadius": "50%",
                            "backgroundColor": "white",
                            "border": "1.5px solid #adb5bd",
                            "textAlign": "center",
                            "fontSize": "0.65rem",
                            "lineHeight": "16px",
                            "marginRight": "6px",
                            "flexShrink": 0,
                        },
                    ),
                    html.Span(
                        r.risk_name,
                        style={"fontSize": "0.70rem", "color": "#495057"},
                    ),
                    html.Span(
                        f"  {r.risk_level}",
                        style={
                            "fontSize": "0.65rem",
                            "color": level_color,
                            "fontWeight": 700,
                            "marginLeft": "4px",
                        },
                    ),
                ],
                style={
                    "display": "flex",
                    "alignItems": "center",
                    "marginBottom": "2px",
                },
            )
        )

    legend = html.Div(
        legend_items,
        style={
            "maxHeight": "120px",
            "overflowY": "auto",
            "paddingRight": "4px",
        },
    )
    return fig, legend


@dash.callback(
    Output("matrix-config-modal", "is_open"),
    Input("configure-matrix-btn", "n_clicks"),
    Input("matrix-cancel-btn", "n_clicks"),
    Input("matrix-save-btn", "n_clicks"),
    State("matrix-config-modal", "is_open"),
    prevent_initial_call=True,
)
def toggle_config_modal(open_n, cancel_n, save_n, is_open):
    ctx = dash.callback_context
    if not ctx.triggered:
        return is_open
    trigger = ctx.triggered[0]["prop_id"]
    return "configure-matrix-btn" in trigger


@dash.callback(
    Output("color-input-LOW", "value"),
    Output("color-input-MEDIUM", "value"),
    Output("color-input-HIGH", "value"),
    Output("color-input-VERY-HIGH", "value"),
    Input("risk-matrix-store", "data"),
    Input("matrix-reset-btn", "n_clicks"),
    prevent_initial_call=False,
)
def sync_color_inputs(store_data, _reset_clicks):
    """Populate modal color pickers from the store, or reset to YAML defaults."""
    ctx = dash.callback_context
    if ctx.triggered and "matrix-reset-btn" in (ctx.triggered[0].get("prop_id", "")):
        cfg    = load_risk_matrix_config()
        colors = cfg.get("level_colors", {})
    else:
        colors = (store_data or {}).get("level_colors", {})
    return (
        colors.get("LOW",       "#8fbc72"),
        colors.get("MEDIUM",    "#f5c842"),
        colors.get("HIGH",      "#e07b39"),
        colors.get("VERY HIGH", "#c0392b"),
    )


@dash.callback(
    Output("risk-matrix-store", "data"),
    Input("matrix-save-btn", "n_clicks"),
    State("color-input-LOW", "value"),
    State("color-input-MEDIUM", "value"),
    State("color-input-HIGH", "value"),
    State("color-input-VERY-HIGH", "value"),
    State("risk-matrix-store", "data"),
    prevent_initial_call=True,
)
def save_matrix_colors(n_clicks, low, medium, high, very_high, store_data):
    """Write updated colors to config/risk_matrix.yaml and push to the store."""
    new_colors = {
        "LOW":       low       or "#8fbc72",
        "MEDIUM":    medium    or "#f5c842",
        "HIGH":      high      or "#e07b39",
        "VERY HIGH": very_high or "#c0392b",
    }
    save_risk_matrix_colors(new_colors)
    config = store_data or load_risk_matrix_config()
    config["level_colors"] = new_colors
    return config


@dash.callback(
    Output("footer-refresh", "children"),
    Input("bu-filter", "value"),
)
def update_footer(_bu):
    last     = get_last_refresh_date()
    date_str = last.strftime("%B %Y") if last else "—"
    return (
        f"Data as of {date_str}  ·  Source: seed_generator  ·  "
        "All values synthetic — no real telemetry"
    )
