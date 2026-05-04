"""
KPI service layer — all database reads for the dashboard in one place.

The overview page, components, and callbacks import from here. They never
query the database directly. This separation means the dashboard code stays
readable and any query optimisation happens in one file.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Optional

import yaml
from sqlalchemy import func

from app.db.models import CanonicalKPIRecord
from app.db.risk_models import RiskRegister
from app.db.session import SessionFactory
from app.models.canonical import compute_rag_status

# ---------------------------------------------------------------------------
# Domain / function / hero-metric mappings
# ---------------------------------------------------------------------------

# NIST CSF 2.0 function → list of domains it covers
CSF_FUNCTION_MAP: dict[str, list[str]] = {
    "Govern":   ["Governance & Policy", "Third-Party Risk"],
    "Identify": ["Asset & Inventory", "Risk Posture"],
    "Protect":  ["Identity & Access", "Vulnerability Management",
                 "Endpoint Security", "Data Protection", "Human Risk & Awareness"],
    "Detect":   ["Threat Detection"],
    "Respond":  ["Incident Response"],
    "Recover":  ["Recovery & Resilience"],
}

# Reverse lookup: domain → NIST CSF function
DOMAIN_CSF_FUNCTION: dict[str, str] = {
    domain: func_name
    for func_name, domains in CSF_FUNCTION_MAP.items()
    for domain in domains
}

# One hero metric per domain — the headline number on the overview card
DOMAIN_HERO_METRIC: dict[str, str] = {
    "Asset & Inventory":        "asset_coverage_pct",
    "Risk Posture":             "composite_risk_index",
    "Governance & Policy":      "policy_freshness_pct",
    "Identity & Access":        "mfa_coverage_pct",
    "Vulnerability Management": "p1_sla_attainment_pct",
    "Endpoint Security":        "edr_coverage_pct",
    "Data Protection":          "encryption_coverage_pct",
    "Threat Detection":         "mttd_hours",
    "Incident Response":        "mttr_hours",
    "Recovery & Resilience":    "rto_attainment_pct",
    "Third-Party Risk":         "vendor_attestation_freshness_pct",
    "Human Risk & Awareness":   "phish_click_rate_pct",
}

# Ordered domain list — controls card rendering order on the overview page
DOMAIN_ORDER: list[str] = [
    "Asset & Inventory",
    "Risk Posture",
    "Governance & Policy",
    "Identity & Access",
    "Vulnerability Management",
    "Endpoint Security",
    "Data Protection",
    "Threat Detection",
    "Incident Response",
    "Recovery & Resilience",
    "Third-Party Risk",
    "Human Risk & Awareness",
]

# URL path for each per-function detail page (Sprint 3)
CSF_PAGE_PATHS: dict[str, str] = {
    "Govern":   "/govern",
    "Identify": "/identify",
    "Protect":  "/protect",
    "Detect":   "/detect",
    "Respond":  "/respond",
    "Recover":  "/recover",
}


# ---------------------------------------------------------------------------
# Return-type dataclasses (session-safe — no lazy-load attributes)
# ---------------------------------------------------------------------------

@dataclass
class HeroMetricRow:
    domain: str
    csf_function: str
    csf_page_path: str
    metric_name: str
    value: float
    target: float
    prior_period_value: Optional[float]
    unit: str
    rag_status: str
    as_of_date: date


@dataclass
class SparklinePoint:
    as_of_date: date
    value: float


@dataclass
class RiskRow:
    id: int
    risk_name: str
    domain: str
    description: str
    likelihood: int
    impact: int
    risk_level: str
    owner: str
    due_date: date
    status: str
    identified_date: date
    business_unit: str


# ---------------------------------------------------------------------------
# Risk matrix config loader
# ---------------------------------------------------------------------------

_RISK_MATRIX_PATH = Path(__file__).parents[2] / "config" / "risk_matrix.yaml"


def load_risk_matrix_config() -> dict:
    """Load the risk matrix configuration from config/risk_matrix.yaml."""
    with open(_RISK_MATRIX_PATH, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def save_risk_matrix_colors(colors: dict[str, str]) -> None:
    """
    Persist updated level colors back to config/risk_matrix.yaml.
    Called by the in-app Configure modal when the user saves changes.
    """
    cfg = load_risk_matrix_config()
    cfg["level_colors"] = colors
    with open(_RISK_MATRIX_PATH, "w", encoding="utf-8") as fh:
        yaml.dump(cfg, fh, allow_unicode=True, default_flow_style=False, sort_keys=False)


# ---------------------------------------------------------------------------
# KPI queries
# ---------------------------------------------------------------------------

def get_latest_hero_metrics(business_unit: Optional[str] = None) -> list[HeroMetricRow]:
    """
    Return the most recent hero metric reading for all twelve domains.

    When business_unit is None or "All", the value is the arithmetic mean
    across all eight BUs for the most recent period. RAG status is derived
    from the aggregated value — it is not averaged.
    """
    session = SessionFactory()
    try:
        results: list[HeroMetricRow] = []

        for domain in DOMAIN_ORDER:
            metric_name = DOMAIN_HERO_METRIC[domain]

            # Most recent date available for this metric
            latest_date: Optional[date] = session.query(
                func.max(CanonicalKPIRecord.as_of_date)
            ).filter(
                CanonicalKPIRecord.metric_name == metric_name
            ).scalar()

            if latest_date is None:
                continue

            if business_unit and business_unit != "All":
                rows = (
                    session.query(CanonicalKPIRecord)
                    .filter(
                        CanonicalKPIRecord.metric_name == metric_name,
                        CanonicalKPIRecord.business_unit == business_unit,
                        CanonicalKPIRecord.as_of_date == latest_date,
                    )
                    .all()
                )
            else:
                rows = (
                    session.query(CanonicalKPIRecord)
                    .filter(
                        CanonicalKPIRecord.metric_name == metric_name,
                        CanonicalKPIRecord.as_of_date == latest_date,
                    )
                    .all()
                )

            if not rows:
                continue

            value = sum(r.value for r in rows) / len(rows)
            prior_values = [r.prior_period_value for r in rows if r.prior_period_value is not None]
            prior = sum(prior_values) / len(prior_values) if prior_values else None
            rag = compute_rag_status(metric_name, value)
            csf_func = DOMAIN_CSF_FUNCTION.get(domain, "Govern")

            results.append(
                HeroMetricRow(
                    domain=domain,
                    csf_function=csf_func,
                    csf_page_path=CSF_PAGE_PATHS.get(csf_func, "/"),
                    metric_name=metric_name,
                    value=round(value, 1),
                    target=rows[0].target,
                    prior_period_value=round(prior, 1) if prior is not None else None,
                    unit=rows[0].unit,
                    rag_status=rag,
                    as_of_date=latest_date,
                )
            )

        return results
    finally:
        session.close()


def get_sparkline_data(
    metric_name: str,
    business_unit: Optional[str] = None,
    months: int = 12,
) -> list[SparklinePoint]:
    """
    Return the last `months` month-end readings for one metric.
    Aggregates across all BUs when business_unit is None or "All".
    """
    session = SessionFactory()
    try:
        # Subquery: last N distinct dates for this metric
        date_subq = (
            session.query(CanonicalKPIRecord.as_of_date)
            .filter(CanonicalKPIRecord.metric_name == metric_name)
            .distinct()
            .order_by(CanonicalKPIRecord.as_of_date.desc())
            .limit(months)
            .subquery()
        )

        if business_unit and business_unit != "All":
            rows = (
                session.query(CanonicalKPIRecord)
                .filter(
                    CanonicalKPIRecord.metric_name == metric_name,
                    CanonicalKPIRecord.business_unit == business_unit,
                    CanonicalKPIRecord.as_of_date.in_(date_subq),
                )
                .order_by(CanonicalKPIRecord.as_of_date)
                .all()
            )
            return [SparklinePoint(as_of_date=r.as_of_date, value=r.value) for r in rows]
        else:
            # Aggregate mean per date
            agg = (
                session.query(
                    CanonicalKPIRecord.as_of_date,
                    func.avg(CanonicalKPIRecord.value).label("avg_value"),
                )
                .filter(
                    CanonicalKPIRecord.metric_name == metric_name,
                    CanonicalKPIRecord.as_of_date.in_(date_subq),
                )
                .group_by(CanonicalKPIRecord.as_of_date)
                .order_by(CanonicalKPIRecord.as_of_date)
                .all()
            )
            return [SparklinePoint(as_of_date=r.as_of_date, value=round(r.avg_value, 1)) for r in agg]
    finally:
        session.close()


def get_all_risks() -> list[RiskRow]:
    """Return all risk register rows for the heatmap."""
    session = SessionFactory()
    try:
        rows = session.query(RiskRegister).filter(
            RiskRegister.status != "Closed"
        ).order_by(
            RiskRegister.likelihood.desc(),
            RiskRegister.impact.desc(),
        ).all()
        return [
            RiskRow(
                id=r.id,
                risk_name=r.risk_name,
                domain=r.domain,
                description=r.description,
                likelihood=r.likelihood,
                impact=r.impact,
                risk_level=r.risk_level,
                owner=r.owner,
                due_date=r.due_date,
                status=r.status,
                identified_date=r.identified_date,
                business_unit=r.business_unit,
            )
            for r in rows
        ]
    finally:
        session.close()


def get_last_refresh_date() -> Optional[date]:
    """Return the most recent as_of_date in the canonical_kpi table."""
    session = SessionFactory()
    try:
        return session.query(func.max(CanonicalKPIRecord.as_of_date)).scalar()
    finally:
        session.close()
