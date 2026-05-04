"""
Database engine, session factory, and table initialization for the CISO Cockpit.

The engine reads DATABASE_URL from the environment (via .env). All other
modules obtain sessions through get_session() — they never create engines
directly.
"""

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.db.base import Base
from app.db.models import CanonicalKPIRecord  # noqa: F401 — ensures table is registered
from app.db.risk_models import RiskRegister  # noqa: F401 — ensures table is registered

load_dotenv()

_DATABASE_URL: str = os.getenv(
    "DATABASE_URL", "sqlite:///data/ciso_cockpit.db"
)

# SQLite requires check_same_thread=False when used with Dash (multi-threaded).
_connect_args = {"check_same_thread": False} if _DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    _DATABASE_URL,
    connect_args=_connect_args,
    echo=False,
)

# expire_on_commit=False: ORM objects remain usable after the session closes.
# Required because Dash reads attributes outside the session context.
SessionFactory = sessionmaker(
    bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
)


def init_db() -> None:
    """
    Create all tables if they do not exist, and ensure the data directory is present.
    Safe to call on every application startup — idempotent.
    """
    if _DATABASE_URL.startswith("sqlite:///"):
        db_path = Path(_DATABASE_URL.replace("sqlite:///", ""))
        db_path.parent.mkdir(parents=True, exist_ok=True)

    Base.metadata.create_all(bind=engine)


def is_db_empty() -> bool:
    """Return True if the canonical_kpi table has no rows."""
    with SessionFactory() as session:
        result = session.execute(text("SELECT COUNT(*) FROM canonical_kpi"))
        return result.scalar() == 0


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """Context manager that yields a database session and handles commit/rollback."""
    session = SessionFactory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
