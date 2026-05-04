"""
Trend chart component — line chart with RAG threshold band overlay.

Shows a metric's 24-month history with shaded zones corresponding to
Green / Amber / Red thresholds from config/rag_thresholds.yaml.
This gives the board immediate visual context for where a value sits
relative to the policy commitment — not just the trend line.
"""

from __future__ import annotations

import plotly.graph_objects as go

from app.models.canonical import _RAG_CONFIG  # module-level loaded config
from app.services.kpi_service import SparklinePoint

# Default colors for the shaded bands
_BAND_GREEN = "rgba(25,135,84,0.08)"
_BAND_AMBER = "rgba(253,126,20,0.10)"
_BAND_RED   = "rgba(220,53,69,0.08)"


def _threshold_bounds(metric_name: str) -> dict | None:
    """
    Return the threshold values for a metric from _RAG_CONFIG, or None if
    the metric is not configured.
    """
    return _RAG_CONFIG.get(metric_name)


def build_trend_figure(
    data: list[SparklinePoint],
    metric_name: str,
    target: float,
    unit: str,
    bu_label: str = "All Business Units",
    title: str | None = None,
) -> go.Figure:
    """
    Build a trend chart with RAG threshold band overlay.

    The chart shades:
      - Green zone: region that maps to green RAG status
      - Amber zone: region that maps to amber RAG status
      - Red zone:   region that maps to red RAG status (extends to chart edge)
    """
    if not data:
        fig = go.Figure()
        fig.update_layout(
            height=300,
            paper_bgcolor="rgba(0,0,0,0)",
            annotations=[dict(text="No data available", showarrow=False,
                               font=dict(size=14, color="#6c757d"),
                               xref="paper", yref="paper", x=0.5, y=0.5)],
        )
        return fig

    dates  = [p.as_of_date for p in data]
    values = [p.value for p in data]
    y_min  = min(values) * 0.90
    y_max  = max(values) * 1.10

    cfg = _threshold_bounds(metric_name)
    direction = cfg.get("direction", "higher_is_better") if cfg else "higher_is_better"

    fig = go.Figure()

    # ── RAG threshold bands ───────────────────────────────────────────────────
    if cfg:
        if direction == "higher_is_better":
            g_thresh = cfg["green_above"]
            a_thresh = cfg["amber_above"]

            # Red zone: below amber threshold
            fig.add_hrect(y0=y_min, y1=a_thresh, fillcolor=_BAND_RED,
                          layer="below", line_width=0)
            # Amber zone: amber → green
            fig.add_hrect(y0=a_thresh, y1=g_thresh, fillcolor=_BAND_AMBER,
                          layer="below", line_width=0)
            # Green zone: above green threshold
            fig.add_hrect(y0=g_thresh, y1=y_max, fillcolor=_BAND_GREEN,
                          layer="below", line_width=0)
        else:  # lower_is_better
            g_thresh = cfg["green_below"]
            a_thresh = cfg["amber_below"]

            # Green zone: below green threshold
            fig.add_hrect(y0=y_min, y1=g_thresh, fillcolor=_BAND_GREEN,
                          layer="below", line_width=0)
            # Amber zone: green → amber
            fig.add_hrect(y0=g_thresh, y1=a_thresh, fillcolor=_BAND_AMBER,
                          layer="below", line_width=0)
            # Red zone: above amber threshold
            fig.add_hrect(y0=a_thresh, y1=y_max, fillcolor=_BAND_RED,
                          layer="below", line_width=0)

    # ── Target reference line ─────────────────────────────────────────────────
    fig.add_hline(
        y=target,
        line_dash="dot",
        line_color="rgba(108,117,125,0.6)",
        line_width=1.5,
        annotation_text=f"Target: {target:.0f} {unit}",
        annotation_position="right",
        annotation_font=dict(size=10, color="#6c757d"),
    )

    # ── Data line ─────────────────────────────────────────────────────────────
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=values,
            mode="lines+markers",
            line=dict(color="#0d6efd", width=2.5),
            marker=dict(size=5, color="#0d6efd"),
            name=bu_label,
            hovertemplate="%{x|%b %Y}: %{y:.1f} " + unit + "<extra></extra>",
        )
    )

    chart_title = title or metric_name.replace("_", " ").title()

    fig.update_layout(
        height=300,
        margin=dict(l=50, r=80, t=36, b=40),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        title=dict(
            text=f"<b>{chart_title}</b>  <span style='font-size:11px;color:#6c757d'>{bu_label}</span>",
            font=dict(size=13),
            x=0,
            xanchor="left",
        ),
        xaxis=dict(
            showgrid=False,
            zeroline=False,
            tickformat="%b %Y",
            tickangle=-30,
            tickfont=dict(size=10),
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="rgba(0,0,0,0.05)",
            zeroline=False,
            tickfont=dict(size=10),
            title=dict(text=unit, font=dict(size=10, color="#6c757d")),
            range=[y_min, y_max],
        ),
        legend=dict(font=dict(size=10)),
        hovermode="x unified",
    )

    return fig
