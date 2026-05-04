"""
CISO Cockpit — Dash multi-page application entrypoint.

Sprint 1: multi-page architecture with persistent top navbar.
The navbar provides links to each NIST CSF function page; the page
container renders whichever page matches the current URL.

Run:
    uv run python -m app.main
"""

import logging
import os

import dash
import dash_bootstrap_components as dbc
from dash import dcc, html
from dotenv import load_dotenv

from app.db.session import init_db, is_db_empty
from app.services.kpi_service import load_risk_matrix_config

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Database bootstrap
# ---------------------------------------------------------------------------

logger.info("Initialising database...")
init_db()

if is_db_empty():
    logger.info("No data found — running seed generator...")
    from data.seed_generator import generate_and_seed
    n = generate_and_seed()
    logger.info("Seeded %d rows.", n)

# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------

app = dash.Dash(
    __name__,
    use_pages=True,
    pages_folder="pages",
    external_stylesheets=[
        dbc.themes.FLATLY,
        "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap",
    ],
    title="CISO Cockpit",
    suppress_callback_exceptions=True,
)

# ---------------------------------------------------------------------------
# Persistent navbar
# ---------------------------------------------------------------------------

_NAV_LINKS = [
    ("Overview",  "/"),
    ("Govern",    "/govern"),
    ("Identify",  "/identify"),
    ("Protect",   "/protect"),
    ("Detect",    "/detect"),
    ("Respond",   "/respond"),
    ("Recover",   "/recover"),
]

_navbar = dbc.Navbar(
    dbc.Container(
        [
            dbc.NavbarBrand(
                "CISO COCKPIT",
                style={
                    "fontWeight": 800,
                    "letterSpacing": "0.12em",
                    "fontSize": "0.95rem",
                },
            ),
            dbc.NavbarToggler(id="navbar-toggler", n_clicks=0),
            dbc.Collapse(
                dbc.Nav(
                    [
                        dbc.NavItem(
                            dbc.NavLink(
                                label,
                                href=path,
                                active="exact",
                                style={"fontSize": "0.82rem", "fontWeight": 500},
                            )
                        )
                        for label, path in _NAV_LINKS
                    ],
                    navbar=True,
                    className="ms-auto",
                ),
                id="navbar-collapse",
                is_open=False,
                navbar=True,
            ),
        ],
        fluid=True,
    ),
    color="dark",
    dark=True,
    sticky="top",
    style={"zIndex": 1030},
)

# ---------------------------------------------------------------------------
# Root layout (persistent across all pages)
# ---------------------------------------------------------------------------

app.layout = html.Div(
    [
        # Risk matrix config — persists in browser memory across page nav
        dcc.Store(
            id="risk-matrix-store",
            storage_type="memory",
            data=load_risk_matrix_config(),
        ),

        _navbar,
        dash.page_container,
    ],
    style={"fontFamily": "'Inter', sans-serif"},
)


# ---------------------------------------------------------------------------
# Navbar mobile toggle
# ---------------------------------------------------------------------------

@app.callback(
    dash.Output("navbar-collapse", "is_open"),
    dash.Input("navbar-toggler", "n_clicks"),
    dash.State("navbar-collapse", "is_open"),
    prevent_initial_call=True,
)
def toggle_navbar(n, is_open):
    return not is_open


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def main() -> None:
    host  = os.getenv("DASH_HOST", "0.0.0.0")
    port  = int(os.getenv("DASH_PORT", "8050"))
    debug = os.getenv("DASH_DEBUG", "true").lower() == "true"
    logger.info("Starting CISO Cockpit at http://localhost:%d", port)
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    main()
