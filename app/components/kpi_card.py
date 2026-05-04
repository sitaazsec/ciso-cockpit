"""
KPI card component — one card per domain on the overview page.

Each card shows: domain label, NIST CSF function, hero metric value,
RAG status, prior-period delta, sparkline, and a link to the
per-function detail page (Sprint 3).
"""

from __future__ import annotations

import plotly.graph_objects as go
from dash import dcc, html
import dash_bootstrap_components as dbc

from app.components.rag_badge import RAG_HEX, RAG_BS, RAG_LABEL
from app.services.kpi_service import HeroMetricRow, SparklinePoint

# Accent color used when RAG status is unknown
_FALLBACK_COLOR = "#6c757d"


def _sparkline_figure(
    data: list[SparklinePoint],
    target: float,
    rag_color: str,
) -> go.Figure:
    """Minimal line chart embedded inside the KPI card."""
    dates = [p.as_of_date for p in data]
    values = [p.value for p in data]

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=dates,
            y=values,
            mode="lines",
            line=dict(color=rag_color, width=2),
            showlegend=False,
            hovertemplate="%{x|%b %Y}: %{y}<extra></extra>",
        )
    )

    # Target reference line
    fig.add_hline(
        y=target,
        line_dash="dot",
        line_color="rgba(108,117,125,0.5)",
        line_width=1,
    )

    fig.update_layout(
        height=55,
        margin=dict(l=0, r=0, t=2, b=2),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
    )

    return fig


def build_kpi_card(
    data: HeroMetricRow,
    sparkline_data: list[SparklinePoint],
) -> dbc.Card:
    """
    Build one domain KPI card for the overview grid.

    Args:
        data:           Hero metric row from kpi_service.get_latest_hero_metrics()
        sparkline_data: 12-month history from kpi_service.get_sparkline_data()
    """
    rag_color = RAG_HEX.get(data.rag_status, _FALLBACK_COLOR)
    rag_bs    = RAG_BS.get(data.rag_status, "secondary")
    rag_label = RAG_LABEL.get(data.rag_status, "Unknown")

    metric_label = data.metric_name.replace("_", " ").title()
    domain_slug  = data.domain.lower().replace(" ", "-").replace("&", "and")

    # Period-over-period delta
    delta_el = html.Span()
    if data.prior_period_value is not None:
        delta = data.value - data.prior_period_value
        arrow = "▲" if delta > 0 else ("▼" if delta < 0 else "—")
        # For "lower is better" metrics a rise is bad — still show raw delta; board can interpret
        delta_el = html.Span(
            f"{arrow} {abs(delta):.1f}  vs prior month",
            style={"fontSize": "0.78rem", "color": "#495057"},
        )

    sparkline_el = dcc.Graph(
        id=f"sparkline-{domain_slug}",
        figure=_sparkline_figure(sparkline_data, data.target, rag_color),
        config={"displayModeBar": False, "staticPlot": True},
        style={"height": "55px"},
        responsive=True,
    ) if sparkline_data else html.Div(style={"height": "55px"})

    return dbc.Card(
        style={
            "border": "none",
            "borderRadius": "6px",
            "boxShadow": "0 1px 6px rgba(0,0,0,0.08)",
            "height": "100%",
            "overflow": "hidden",
        },
        children=[
            # Coloured top border — RAG at a glance
            html.Div(style={"height": "4px", "backgroundColor": rag_color}),

            dbc.CardHeader(
                dbc.Row(
                    [
                        dbc.Col(
                            html.Span(
                                data.domain.upper(),
                                style={
                                    "fontSize": "0.62rem",
                                    "fontWeight": 700,
                                    "letterSpacing": "0.06em",
                                    "color": "#6c757d",
                                },
                            ),
                            width="auto",
                        ),
                        dbc.Col(
                            dbc.Badge(
                                data.csf_function,
                                color="light",
                                text_color="secondary",
                                style={"fontSize": "0.60rem"},
                            ),
                            width="auto",
                            className="ms-auto",
                        ),
                    ],
                    align="center",
                    className="g-0",
                ),
                style={"backgroundColor": "#f8f9fa", "padding": "8px 12px"},
            ),

            dbc.CardBody(
                [
                    html.Div(
                        metric_label,
                        style={
                            "fontSize": "0.80rem",
                            "fontWeight": 600,
                            "color": "#212529",
                            "marginBottom": "6px",
                            "lineHeight": "1.2",
                        },
                    ),

                    # Value + unit
                    html.Div(
                        [
                            html.Span(
                                f"{data.value:.1f}",
                                style={
                                    "fontSize": "1.9rem",
                                    "fontWeight": 800,
                                    "lineHeight": 1,
                                    "color": rag_color,
                                },
                            ),
                            html.Span(
                                f" {data.unit}",
                                style={"fontSize": "0.85rem", "color": "#6c757d"},
                            ),
                        ],
                        style={"marginBottom": "6px"},
                    ),

                    # RAG badge + target
                    dbc.Row(
                        [
                            dbc.Col(
                                dbc.Badge(rag_label, color=rag_bs, pill=True,
                                          style={"fontSize": "0.65rem"}),
                                width="auto",
                            ),
                            dbc.Col(
                                html.Span(
                                    f"Target  {data.target:.0f} {data.unit}",
                                    style={"fontSize": "0.72rem", "color": "#6c757d"},
                                ),
                                width="auto",
                                className="ms-2",
                            ),
                        ],
                        className="g-0 align-items-center",
                        style={"marginBottom": "4px"},
                    ),

                    delta_el,

                    # Sparkline
                    html.Div(sparkline_el, style={"marginTop": "8px"}),
                ],
                style={"padding": "10px 12px 6px"},
            ),

            dbc.CardFooter(
                dbc.Button(
                    "View details →",
                    href=data.csf_page_path,
                    color="link",
                    size="sm",
                    style={"fontSize": "0.72rem", "padding": "0", "color": "#0d6efd"},
                ),
                style={"backgroundColor": "#f8f9fa", "padding": "6px 12px"},
            ),
        ],
    )
