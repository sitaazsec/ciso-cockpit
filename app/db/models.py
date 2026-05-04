"""
SQLAlchemy ORM model mirroring the CanonicalKPI Pydantic contract.

The UNIQUE constraint on (domain, metric_name, business_unit, as_of_date)
enforces one measurement per metric per BU per period. The integer surrogate
key is used for joins; the composite constraint is the semantic identity.
"""

from datetime import date
from typing import Optional

from sqlalchemy import Boolean, Date, Float, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class CanonicalKPIRecord(Base):
    __tablename__ = "canonical_kpi"
    __table_args__ = (
        UniqueConstraint(
            "domain",
            "metric_name",
            "business_unit",
            "as_of_date",
            name="uq_kpi_row",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # ── Core measurement ──────────────────────────────────────────────────────
    domain: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    metric_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    target: Mapped[float] = mapped_column(Float, nullable=False)
    prior_period_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)
    rag_status: Mapped[str] = mapped_column(String(8), nullable=False, index=True)
    business_unit: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    as_of_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)

    # ── Provenance ────────────────────────────────────────────────────────────
    source_system: Mapped[str] = mapped_column(String(128), nullable=False)
    source_record_id: Mapped[str] = mapped_column(String(256), nullable=False)
    translation_model: Mapped[str] = mapped_column(String(128), nullable=False)
    translation_prompt_version: Mapped[str] = mapped_column(String(64), nullable=False)
    translation_confidence: Mapped[float] = mapped_column(Float, nullable=False)
    human_reviewed_bool: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    source_excerpt: Mapped[str] = mapped_column(String(1024), nullable=False)

    def __repr__(self) -> str:
        return (
            f"<CanonicalKPIRecord "
            f"domain={self.domain!r} "
            f"metric={self.metric_name!r} "
            f"bu={self.business_unit!r} "
            f"date={self.as_of_date} "
            f"value={self.value} "
            f"rag={self.rag_status}>"
        )
