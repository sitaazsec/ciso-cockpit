"""
Risk heatmap component — 5×5 likelihood × impact matrix with configurable
level colors and interactive risk dots.

The figure is rebuilt from a dict config so that the in-app color editor
can update it without an app restart.
"""

from __future__ import annotations

import plotly.graph_objects as go
from dash import dcc, html
import dash_bootstrap_components as dbc

from app.services.kpi_service import RiskRow

# Numeric score used internally for each level (drives the colorscale)
_LEVEL_SCORE: dict[str, int] = {
    "LOW":       1,
    "MEDIUM":    2,
    "HIGH":      3,
    "VERY HIGH": 4,
}


def _build_colorscale(colors: dict[str, str]) -> list[list]:
    """
    Produce a discrete Plotly colorscale mapping level scores 1–4 to the
    configured hex colors. Setting zmin=0.5 / zmax=4.5 centres each integer
    inside its colour band.
    """
    low  = colors.get("LOW",       "#8fbc72")
    med  = colors.get("MEDIUM",    "#f5c842")
    high = colors.get("HIGH",      "#e07b39")
    vhgh = colors.get("VERY HIGH", "#c0392b")

    return [
        [0.00, low],  [0.25, low],
        [0.25, med],  [0.50, med],
        [0.50, high], [0.75, high],
        [0.75, vhgh], [1.00, vhgh],
    ]


def build_heatmap_figure(
    matrix_config: dict,
    risks: list[RiskRow],
) -> go.Figure:
    """
    Build the 5×5 risk matrix figure.

    Args:
        matrix_config: dict loaded from config/risk_matrix.yaml (or the Store)
        risks:         list of RiskRow from kpi_service.get_all_risks()
    """
    matrix      = matrix_config.get("matrix", {})
    prob_labels = matrix_config.get("probability_labels", {})
    imp_labels  = matrix_config.get("impact_labels", {})
    colors      = matrix_config.get("level_colors", {})

    # Build z matrix: rows = probability 1→5 (bottom→top), cols = impact 1→5
    z: list[list[int]] = []
    cell_text: list[list[str]] = []
    for p in range(1, 6):
        row_scores: list[int] = []
        row_text:   list[str] = []
        for i in range(1, 6):
            level = matrix.get(str(p), [])[i - 1] if matrix.get(str(p)) else "MEDIUM"
            row_scores.append(_LEVEL_SCORE.get(level, 2))
            row_text.append(level)
        z.append(row_scores)
        cell_text.append(row_text)

    colorscale = _build_colorscale(colors)

    p_tick_labels = [prob_labels.get(str(p), str(p)) for p in range(1, 6)]
    i_tick_labels = [imp_labels.get(str(i), str(i)) for i in range(1, 6)]

    fig = go.Figure()

    # Background color matrix
    fig.add_trace(
        go.Heatmap(
            z=z,
            x=list(range(1, 6)),
            y=list(range(1, 6)),
            colorscale=colorscale,
            zmin=0.5,
            zmax=4.5,
            showscale=False,
            text=cell_text,
            texttemplate="%{text}",
            textfont=dict(size=9, color="rgba(0,0,0,0.55)", family="Inter, sans-serif"),
            hovertemplate=(
                "Probability: %{y}<br>"
                "Impact: %{x}<br>"
                "Level: %{text}<extra></extra>"
            ),
            xgap=2,
            ygap=2,
        )
    )

    # Risk dots — numbered for legend below the chart
    if risks:
        fig.add_trace(
            go.Scatter(
                x=[r.impact for r in risks],
                y=[r.likelihood for r in risks],
                mode="markers+text",
                marker=dict(
                    size=22,
                    color="rgba(255,255,255,0.90)",
                    line=dict(width=2, color="rgba(33,37,41,0.70)"),
                ),
                text=[str(i + 1) for i in range(len(risks))],
                textposition="middle center",
                textfont=dict(size=9, color="#212529", family="Inter, sans-serif"),
                customdata=[
                    [r.risk_name, r.owner, r.due_date.strftime("%d %b %Y"), r.risk_level]
                    for r in risks
                ],
                hovertemplate=(
                    "<b>%{customdata[0]}</b><br>"
                    "Level: %{customdata[3]}<br>"
                    "Owner: %{customdata[1]}<br>"
                    "Due: %{customdata[2]}<extra></extra>"
                ),
                showlegend=False,
            )
        )

    fig.update_layout(
        margin=dict(l=60, r=10, t=10, b=60),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(
            tickmode="array",
            tickvals=list(range(1, 6)),
            ticktext=i_tick_labels,
            tickfont=dict(size=10),
            title=dict(text="IMPACT", font=dict(size=11, color="#495057")),
            showgrid=False,
            zeroline=False,
            fixedrange=True,
        ),
        yaxis=dict(
            tickmode="array",
            tickvals=list(range(1, 6)),
            ticktext=p_tick_labels,
            tickfont=dict(size=10),
            title=dict(text="PROBABILITY", font=dict(size=11, color="#495057")),
            showgrid=False,
            zeroline=False,
            fixedrange=True,
            autorange=True,
        ),
        height=320,
    )

    return fig


def build_configure_modal(current_colors: dict[str, str]) -> dbc.Modal:
    """
    Return a Bootstrap modal for editing the four risk level colors.
    Inputs have IDs consumed by the overview page callback.
    """
    def _color_row(level: str, default: str) -> dbc.Row:
        return dbc.Row(
            [
                dbc.Col(
                    html.Div(
                        html.Span(
                            level,
                            className="badge rounded-pill",
                            style={
                                "backgroundColor": current_colors.get(level, default),
                                "color": "#fff" if level in ("HIGH", "VERY HIGH") else "#212529",
                                "fontSize": "0.78rem",
                                "padding": "5px 10px",
                            },
                        ),
                    ),
                    width=5,
                ),
                dbc.Col(
                    dbc.Input(
                        id=f"color-input-{level.replace(' ', '-')}",
                        type="color",
                        value=current_colors.get(level, default),
                        style={"width": "52px", "height": "34px", "padding": "2px", "cursor": "pointer"},
                    ),
                    width=3,
                ),
                dbc.Col(
                    html.Small(
                        current_colors.get(level, default),
                        style={"fontFamily": "monospace", "color": "#6c757d"},
                    ),
                    width=4,
                ),
            ],
            className="mb-3 align-items-center",
        )

    return dbc.Modal(
        [
            dbc.ModalHeader(dbc.ModalTitle("Configure Risk Matrix Colors")),
            dbc.ModalBody(
                [
                    html.P(
                        "Adjust the color assigned to each risk level. "
                        "Changes apply immediately and are saved to config/risk_matrix.yaml.",
                        style={"fontSize": "0.85rem", "color": "#6c757d"},
                    ),
                    _color_row("LOW",       "#8fbc72"),
                    _color_row("MEDIUM",    "#f5c842"),
                    _color_row("HIGH",      "#e07b39"),
                    _color_row("VERY HIGH", "#c0392b"),
                ]
            ),
            dbc.ModalFooter(
                [
                    dbc.Button("Reset to defaults", id="matrix-reset-btn",
                               color="light", size="sm", className="me-auto"),
                    dbc.Button("Cancel", id="matrix-cancel-btn",
                               color="secondary", outline=True, size="sm", className="me-2"),
                    dbc.Button("Save", id="matrix-save-btn",
                               color="primary", size="sm"),
                ]
            ),
        ],
        id="matrix-config-modal",
        is_open=False,
        size="md",
    )
