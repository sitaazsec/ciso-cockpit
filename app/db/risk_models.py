"""
SQLAlchemy ORM model for the risk register.

Each row is a named enterprise risk positioned on the 5×5 likelihood × impact
matrix. The risk_level field is computed from the matrix configuration at
insert time and stored for query performance — it does not need to be
recomputed on every read.
"""

from datetime import date

from sqlalchemy import CheckConstraint, Date, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RiskRegister(Base):
    __tablename__ = "risk_register"
    __table_args__ = (
        CheckConstraint("likelihood BETWEEN 1 AND 5", name="ck_likelihood_range"),
        CheckConstraint("impact BETWEEN 1 AND 5", name="ck_impact_range"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    risk_name: Mapped[str] = mapped_column(String(256), nullable=False)
    domain: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    description: Mapped[str] = mapped_column(String(512), nullable=False)

    likelihood: Mapped[int] = mapped_column(Integer, nullable=False)   # 1–5
    impact: Mapped[int] = mapped_column(Integer, nullable=False)        # 1–5
    risk_level: Mapped[str] = mapped_column(String(16), nullable=False) # LOW / MEDIUM / HIGH / VERY HIGH

    owner: Mapped[str] = mapped_column(String(128), nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="Open"
    )  # Open | In Treatment | Accepted | Closed
    identified_date: Mapped[date] = mapped_column(Date, nullable=False)
    business_unit: Mapped[str] = mapped_column(String(64), nullable=False, index=True)

    def __repr__(self) -> str:
        return (
            f"<RiskRegister id={self.id} "
            f"name={self.risk_name!r} "
            f"L={self.likelihood} I={self.impact} "
            f"level={self.risk_level!r}>"
        )
