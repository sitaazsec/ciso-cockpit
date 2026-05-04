"""Reusable RAG status badge component."""

from dash import html
import dash_bootstrap_components as dbc

RAG_HEX: dict[str, str] = {
    "green": "#198754",
    "amber": "#fd7e14",
    "red":   "#dc3545",
}

RAG_BS: dict[str, str] = {
    "green": "success",
    "amber": "warning",
    "red":   "danger",
}

RAG_LABEL: dict[str, str] = {
    "green": "On Track",
    "amber": "At Risk",
    "red":   "Off Track",
}


def rag_badge(status: str, size: str = "normal") -> dbc.Badge:
    """
    Return a pill-shaped RAG badge.

    Args:
        status: "green" | "amber" | "red"
        size:   "small" reduces font size for compact card headers
    """
    style = {"fontSize": "0.70rem"} if size == "small" else {}
    return dbc.Badge(
        RAG_LABEL.get(status, status.title()),
        color=RAG_BS.get(status, "secondary"),
        pill=True,
        style=style,
    )


def rag_dot(status: str) -> html.Span:
    """Inline colored circle — used in compact table rows."""
    color = RAG_HEX.get(status, "#6c757d")
    return html.Span(
        "●",
        style={"color": color, "fontSize": "0.9rem", "marginRight": "6px"},
    )
