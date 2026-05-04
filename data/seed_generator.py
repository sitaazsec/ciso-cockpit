"""
Seed generator for the CISO Cockpit canonical KPI store.

Produces 24 months of realistic synthetic data across 33 KPIs and 8 business
units (~5,760 rows total). Three seasonality patterns are baked in:

  1. Q4 phishing spikes (October–December): phish_click_rate_pct rises 30–60%
     above the monthly baseline, then recovers in January.
  2. Post-incident MTTR step-improvement (effective from August 2025): a
     simulated Severity-1 incident in July 2025 triggers process improvements
     visible in mttr_hours and post_incident_actions_open from month 15 onward.
  3. Gradual EDR coverage growth: linear progression from ~75% to ~95% over
     the full 24-month window, reflecting a multi-year deployment programme.

All provenance fields are set to indicate synthetic origin. These rows are
never confused with real translated data by the governance layer.

Run directly:
    uv run python -m data.seed_generator

Or call programmatically:
    from data.seed_generator import generate_and_seed
    generate_and_seed()
"""

import calendar
import logging
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import yaml

# Ensure project root is on sys.path when run as __main__
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parents[1]))

from app.db.models import CanonicalKPIRecord
from app.db.risk_models import RiskRegister
from app.db.session import get_session, init_db, is_db_empty
from app.models.canonical import CanonicalKPI, compute_rag_status

_RISK_MATRIX_PATH = Path(__file__).parents[1] / "config" / "risk_matrix.yaml"
_RISK_REFERENCE_DATE = date(2026, 4, 30)  # most recent data point

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Generation parameters
# ---------------------------------------------------------------------------

SEED = 42  # fixed seed → reproducible output every run
START_YEAR, START_MONTH = 2024, 5  # first data point: May 2024
NUM_MONTHS = 24  # covers May 2024 – April 2026
INCIDENT_MONTH_INDEX = 14  # July 2025 (0-indexed from May 2024)

BUSINESS_UNITS = [
    "Corporate",
    "Engineering",
    "Technology",
    "Finance",
    "Sales",
    "Operations",
    "Supply Chain",
    "Legal",
]

# Security maturity offset per BU.
# Positive = BU performs above the org average.
# Applied directionally: lifts "higher_is_better" metrics, lowers "lower_is_better".
BU_MATURITY: dict[str, float] = {
    "Corporate": 0.05,
    "Technology": 0.03,
    "Finance": 0.04,
    "Legal": 0.02,
    "Engineering": 0.01,
    "Operations": -0.03,
    "Supply Chain": -0.05,
    "Sales": -0.06,
}

# ---------------------------------------------------------------------------
# KPI catalog
# Columns: (domain, unit, base_value, target, monthly_trend, noise_std, min_val, max_val)
#
# base_value   : org-average starting value at month 0 (May 2024)
# monthly_trend: improvement per month in native units (always expressed as improvement,
#                applied in the favourable direction)
# noise_std    : Gaussian noise standard deviation in native units
# min/max      : hard clamps after all adjustments
# ---------------------------------------------------------------------------

KPI_CATALOG: dict[str, tuple] = {
    # ── Asset & Inventory ─────────────────────────────────────────────────────
    "asset_coverage_pct":               ("Asset & Inventory",        "pct",    88.0,  98.0,  0.25,  1.0,   50.0, 100.0),
    "shadow_it_count":                  ("Asset & Inventory",        "count",  25.0,   0.0,  0.40,  2.5,    0.0, 100.0),

    # ── Risk Posture ──────────────────────────────────────────────────────────
    "composite_risk_index":             ("Risk Posture",             "index",  52.0,  20.0,  0.55,  2.5,    0.0, 100.0),
    "top_risks_aging_days":             ("Risk Posture",             "days",   95.0,  30.0,  1.20,  6.0,    0.0, 365.0),

    # ── Governance & Policy ───────────────────────────────────────────────────
    "policy_freshness_pct":             ("Governance & Policy",      "pct",    78.0,  95.0,  0.30,  2.0,   50.0, 100.0),
    "exception_backlog_count":          ("Governance & Policy",      "count",  18.0,   0.0,  0.25,  2.0,    0.0,  60.0),

    # ── Identity & Access ─────────────────────────────────────────────────────
    "mfa_coverage_pct":                 ("Identity & Access",        "pct",    82.0, 100.0,  0.40,  1.5,   50.0, 100.0),
    "privileged_account_hygiene_pct":   ("Identity & Access",        "pct",    80.0, 100.0,  0.35,  2.0,   50.0, 100.0),
    "orphaned_accounts_count":          ("Identity & Access",        "count",  22.0,   0.0,  0.35,  2.5,    0.0,  80.0),

    # ── Vulnerability Management ──────────────────────────────────────────────
    "kev_exposure_count":               ("Vulnerability Management", "count",   8.0,   0.0,  0.15,  1.5,    0.0,  30.0),
    "p1_sla_attainment_pct":            ("Vulnerability Management", "pct",    82.0, 100.0,  0.35,  2.5,   40.0, 100.0),
    "vuln_mttr_days":                   ("Vulnerability Management", "days",   38.0,   7.0,  0.45,  3.0,    1.0, 120.0),

    # ── Endpoint Security — EDR growth baked into monthly_trend ──────────────
    "edr_coverage_pct":                 ("Endpoint Security",        "pct",    75.0, 100.0,  0.87,  1.5,   50.0, 100.0),
    "agent_health_pct":                 ("Endpoint Security",        "pct",    88.0, 100.0,  0.22,  2.0,   60.0, 100.0),
    "isolation_count":                  ("Endpoint Security",        "count",   6.0,   0.0,  0.06,  1.5,    0.0,  25.0),

    # ── Data Protection ───────────────────────────────────────────────────────
    "dlp_events_count":                 ("Data Protection",          "count",  85.0,   0.0,  1.20, 10.0,    0.0, 500.0),
    "encryption_coverage_pct":          ("Data Protection",          "pct",    91.0, 100.0,  0.22,  1.0,   70.0, 100.0),
    "dsar_turnaround_days":             ("Data Protection",          "days",   26.0,  15.0,  0.22,  2.0,    1.0,  30.0),

    # ── Threat Detection ──────────────────────────────────────────────────────
    "mttd_hours":                       ("Threat Detection",         "hours",  68.0,   8.0,  1.60,  5.0,    1.0, 240.0),
    "alert_volume_count":               ("Threat Detection",         "count",1800.0, 300.0, 12.00,100.0,  100.0,5000.0),
    "false_positive_rate_pct":          ("Threat Detection",         "pct",    32.0,   5.0,  0.52,  3.0,    0.0, 100.0),

    # ── Incident Response — post-incident seasonality applied in code ─────────
    "mttr_hours":                       ("Incident Response",        "hours",  18.0,   2.0,  0.28,  2.0,    0.5, 120.0),
    "sev1_count":                       ("Incident Response",        "count",   4.5,   0.0,  0.06,  1.2,    0.0,  15.0),
    "post_incident_actions_open":       ("Incident Response",        "count",  12.0,   0.0,  0.22,  2.0,    0.0,  40.0),

    # ── Recovery & Resilience ─────────────────────────────────────────────────
    "rto_attainment_pct":               ("Recovery & Resilience",    "pct",    85.0, 100.0,  0.22,  2.5,   50.0, 100.0),
    "rpo_attainment_pct":               ("Recovery & Resilience",    "pct",    88.0, 100.0,  0.16,  2.0,   50.0, 100.0),
    "bcp_test_pass_rate_pct":           ("Recovery & Resilience",    "pct",    80.0, 100.0,  0.28,  3.0,   40.0, 100.0),

    # ── Third-Party Risk ──────────────────────────────────────────────────────
    "vendor_attestation_freshness_pct": ("Third-Party Risk",         "pct",    72.0,  95.0,  0.45,  3.0,   40.0, 100.0),
    "high_risk_vendor_count":           ("Third-Party Risk",         "count",  12.0,   0.0,  0.12,  1.5,    0.0,  30.0),
    "residual_risk_score":              ("Third-Party Risk",         "score",  48.0,  15.0,  0.55,  4.0,    0.0, 100.0),

    # ── Human Risk & Awareness — Q4 seasonality applied in code ──────────────
    "phish_click_rate_pct":             ("Human Risk & Awareness",   "pct",    12.0,   2.0,  0.15,  1.5,    0.0,  50.0),
    "phish_report_rate_pct":            ("Human Risk & Awareness",   "pct",    12.0,  40.0,  0.45,  2.5,    0.0, 100.0),
    "security_training_completion_pct": ("Human Risk & Awareness",   "pct",    78.0, 100.0,  0.32,  2.0,   40.0, 100.0),
}

# Metrics where improvement means increasing the value
_HIGHER_IS_BETTER: frozenset[str] = frozenset(
    {
        "asset_coverage_pct",
        "policy_freshness_pct",
        "mfa_coverage_pct",
        "privileged_account_hygiene_pct",
        "p1_sla_attainment_pct",
        "edr_coverage_pct",
        "agent_health_pct",
        "encryption_coverage_pct",
        "rto_attainment_pct",
        "rpo_attainment_pct",
        "bcp_test_pass_rate_pct",
        "vendor_attestation_freshness_pct",
        "phish_report_rate_pct",
        "security_training_completion_pct",
    }
)


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def _month_end_date(year: int, month: int) -> date:
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, last_day)


def _period_dates() -> list[date]:
    """Month-end dates for the full generation window."""
    dates: list[date] = []
    y, m = START_YEAR, START_MONTH
    for _ in range(NUM_MONTHS):
        dates.append(_month_end_date(y, m))
        m += 1
        if m > 12:
            m, y = 1, y + 1
    return dates


def _bu_adjusted_base(metric_name: str, base_value: float, bu: str) -> float:
    """
    Shift the org-average base in the favourable direction by the BU's maturity
    offset. A BU with positive maturity performs better than the org average.
    """
    offset = BU_MATURITY.get(bu, 0.0)
    if metric_name in _HIGHER_IS_BETTER:
        return base_value * (1.0 + offset)
    else:
        # Lower is better: positive maturity offset → lower starting value (better)
        return base_value * (1.0 - offset)


def _trajectory_value(
    base: float,
    monthly_trend: float,
    month_index: int,
    metric_name: str,
) -> float:
    """
    Compute the trended value at a given month index.
    monthly_trend is always expressed as an improvement magnitude;
    direction is applied here based on metric type.
    """
    if metric_name in _HIGHER_IS_BETTER:
        return base + monthly_trend * month_index
    else:
        return base - monthly_trend * month_index


def _apply_seasonality(
    metric_name: str,
    value: float,
    month_index: int,
    period_date: date,
) -> float:
    """Apply the three specified seasonal patterns."""
    month = period_date.month

    # ── Pattern 1: Q4 phishing spike ─────────────────────────────────────────
    if metric_name == "phish_click_rate_pct" and month in (10, 11, 12):
        spike_multiplier = {10: 1.30, 11: 1.50, 12: 1.60}[month]
        value *= spike_multiplier

    # ── Pattern 2: Post-incident MTTR step-improvement ───────────────────────
    # Simulated Sev-1 in July 2025 (INCIDENT_MONTH_INDEX = 14).
    # The incident month shows elevated sev-1 count and mttr.
    # From August 2025 onward, process improvements compress mttr significantly.

    if metric_name == "sev1_count" and month_index == INCIDENT_MONTH_INDEX:
        value += 4.0  # four additional Sev-1s in the incident month

    if metric_name == "post_incident_actions_open":
        if month_index == INCIDENT_MONTH_INDEX:
            value += 20.0  # post-incident review generates immediate action backlog
        elif month_index > INCIDENT_MONTH_INDEX:
            months_post = month_index - INCIDENT_MONTH_INDEX
            # Residual spike decays as actions are closed (~35% per month)
            residual = 20.0 * max(0.0, (1.0 - 0.35) ** months_post)
            value += residual

    if metric_name == "mttr_hours" and month_index > INCIDENT_MONTH_INDEX:
        months_post = month_index - INCIDENT_MONTH_INDEX
        # Step-change improvement: process investment after the incident
        # compounds on top of the regular trend (~7% reduction per month post-incident)
        improvement_factor = max(0.45, (1.0 - 0.07) ** months_post)
        value *= improvement_factor

    # ── Pattern 3: EDR growth ─────────────────────────────────────────────────
    # Handled entirely by the monthly_trend in KPI_CATALOG (0.87 pct/month).
    # No additional overlay needed.

    return value


def _generate_series(
    metric_name: str,
    base_val: float,
    monthly_trend: float,
    noise_std: float,
    min_val: float,
    max_val: float,
    bu: str,
    period_dates: list[date],
    rng: np.random.Generator,
) -> list[float]:
    """
    Generate the full 24-month value series for one (metric, BU) pair.
    """
    bu_base = _bu_adjusted_base(metric_name, base_val, bu)
    values: list[float] = []

    for idx, pd in enumerate(period_dates):
        v = _trajectory_value(bu_base, monthly_trend, idx, metric_name)
        v += float(rng.normal(0.0, noise_std))
        v = _apply_seasonality(metric_name, v, idx, pd)
        v = float(np.clip(v, min_val, max_val))
        values.append(round(v, 1))

    return values


# ---------------------------------------------------------------------------
# Risk register seed data
# ---------------------------------------------------------------------------


def _get_risk_level(likelihood: int, impact: int) -> str:
    """Compute risk level from config/risk_matrix.yaml for a given (L, I) pair."""
    with open(_RISK_MATRIX_PATH, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    # Matrix rows keyed as string integers; impact is 0-indexed in the list
    return cfg["matrix"][str(likelihood)][impact - 1]


def _rd(days_offset: int) -> date:
    """Return a date offset from the risk reference date."""
    return _RISK_REFERENCE_DATE + timedelta(days=days_offset)


# Each tuple: (risk_name, domain, description, likelihood, impact,
#               owner, due_days, status, identified_days_ago, business_unit)
_RISK_SEED: list[tuple] = [
    (
        "Unpatched CISA KEV exposure in production workloads",
        "Vulnerability Management",
        "Three CISA Known Exploited Vulnerabilities remain unpatched across production API servers.",
        4, 5, "VP Engineering", 14, "Open", -45, "Technology",
    ),
    (
        "Ransomware exposure via unprotected backup estate",
        "Recovery & Resilience",
        "Backup systems for two business-critical applications lack EDR coverage and network isolation.",
        3, 5, "Director of Infrastructure", 30, "In Treatment", -90, "Operations",
    ),
    (
        "Orphaned privileged accounts in cloud IAM",
        "Identity & Access",
        "Seventeen privileged accounts remain active for employees who departed over 30 days ago.",
        2, 5, "IAM Program Lead", 60, "In Treatment", -180, "Corporate",
    ),
    (
        "MFA enforcement gap in Sales and Operations",
        "Identity & Access",
        "MFA is enrolled but not enforced for 340 accounts in Sales and Operations BUs.",
        4, 4, "Director of Identity", 21, "Open", -60, "Sales",
    ),
    (
        "EDR deployment gap in legacy server estate",
        "Endpoint Security",
        "Sixty-two legacy application servers remain outside EDR coverage due to OS compatibility constraints.",
        3, 4, "VP Engineering", 45, "In Treatment", -120, "Operations",
    ),
    (
        "Elevated phishing click rate in Q4 campaign cohort",
        "Human Risk & Awareness",
        "Sales BU click rate reached 18% in Q4 — 6× the organization target. Contextual training deployed.",
        5, 3, "Security Awareness Lead", 7, "Open", -14, "Sales",
    ),
    (
        "Unsanctioned cloud storage and collaboration tools in Engineering",
        "Asset & Inventory",
        "Network discovery identified 31 unsanctioned SaaS services in active use across Engineering.",
        4, 3, "CISO", 90, "In Treatment", -90, "Engineering",
    ),
    (
        "Third-party cloud storage vendor: SOC 2 attestation expired",
        "Third-Party Risk",
        "Primary cloud storage vendor's SOC 2 Type II report is 14 months old — outside the 12-month policy window.",
        3, 4, "Third-Party Risk Manager", 30, "Open", -60, "Corporate",
    ),
    (
        "BCP not tested for cloud-hosted workload recovery",
        "Recovery & Resilience",
        "The current BCP was authored before the cloud migration. Cloud workload recovery scenarios have never been exercised.",
        3, 4, "Director of IT", 60, "Open", -120, "Technology",
    ),
    (
        "Policy exception backlog: eight items exceeding 90-day review threshold",
        "Governance & Policy",
        "Eight open policy exceptions have passed their 90-day review date without disposition — accepted, remediated, or escalated.",
        3, 3, "GRC Manager", 14, "Open", -180, "Corporate",
    ),
    (
        "Departing employee access not deprovisioned within SLA",
        "Identity & Access",
        "Four accounts in Supply Chain BU remain active 72+ hours after offboarding completion.",
        2, 4, "IAM Program Lead", 21, "Open", -30, "Supply Chain",
    ),
    (
        "Vendor attestation lag in Supply Chain tier-2 portfolio",
        "Third-Party Risk",
        "Eleven tier-2 Supply Chain vendors are past their annual attestation renewal date.",
        3, 2, "Third-Party Risk Manager", 90, "In Treatment", -90, "Supply Chain",
    ),
    (
        "DLP confirmed violations up 40% in Finance BU",
        "Data Protection",
        "Finance BU recorded 12 confirmed DLP violations in the last quarter, up from 8 in the prior period.",
        2, 3, "Data Protection Officer", 60, "Open", -45, "Finance",
    ),
    (
        "Security awareness training below threshold in Legal",
        "Human Risk & Awareness",
        "Legal BU training completion is at 81% — below the 95% Green threshold — with 30 days remaining in the cycle.",
        2, 2, "Security Awareness Lead", 120, "Open", -60, "Legal",
    ),
    (
        "Residual encryption gap in legacy application tier",
        "Data Protection",
        "Four legacy application databases have not been migrated to the approved encryption standard.",
        1, 3, "Director of Application Security", 90, "In Treatment", -120, "Operations",
    ),
]


def _seed_risks(force: bool = False) -> int:
    """Insert synthetic risk register rows. Clears existing seed risks when force=True."""
    with get_session() as session:
        if force:
            session.query(RiskRegister).delete(synchronize_session=False)

        count = 0
        for (
            risk_name, domain, description, likelihood, impact,
            owner, due_days, status, identified_days_ago, business_unit,
        ) in _RISK_SEED:
            risk_level = _get_risk_level(likelihood, impact)
            record = RiskRegister(
                risk_name=risk_name,
                domain=domain,
                description=description,
                likelihood=likelihood,
                impact=impact,
                risk_level=risk_level,
                owner=owner,
                due_date=_rd(due_days),
                status=status,
                identified_date=_rd(identified_days_ago),
                business_unit=business_unit,
            )
            session.add(record)
            count += 1

    logger.info("Seeded %d risk register rows.", count)
    return count


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def generate_and_seed(force: bool = False) -> int:
    """
    Generate synthetic canonical KPI rows and persist them to the database.

    Args:
        force: When True, existing seed rows are removed and regenerated.
               When False, generation is skipped if the table already has rows.

    Returns:
        Number of rows inserted.
    """
    init_db()

    if not force and not is_db_empty():
        logger.info("Database already contains data — skipping seed. Use force=True to reseed.")
        return 0

    if force:
        with get_session() as session:
            deleted = (
                session.query(CanonicalKPIRecord)
                .filter(CanonicalKPIRecord.source_system == "seed_generator")
                .delete(synchronize_session=False)
            )
            logger.info("Removed %d existing seed rows before regeneration.", deleted)

    rng = np.random.default_rng(SEED)
    dates = _period_dates()
    rows_inserted = 0

    with get_session() as session:
        for metric_name, catalog_entry in KPI_CATALOG.items():
            domain, unit, base_val, target, trend, noise_std, min_v, max_v = catalog_entry

            for bu in BUSINESS_UNITS:
                series = _generate_series(
                    metric_name=metric_name,
                    base_val=base_val,
                    monthly_trend=trend,
                    noise_std=noise_std,
                    min_val=min_v,
                    max_val=max_v,
                    bu=bu,
                    period_dates=dates,
                    rng=rng,
                )

                for idx, (value, period_date) in enumerate(zip(series, dates)):
                    prior = series[idx - 1] if idx > 0 else None
                    rag = compute_rag_status(metric_name, value)
                    bu_slug = bu.lower().replace(" ", "_")
                    record_id = (
                        f"{metric_name}_{bu_slug}_{period_date.strftime('%Y%m')}"
                    )

                    kpi = CanonicalKPI(
                        domain=domain,
                        metric_name=metric_name,
                        value=value,
                        target=target,
                        prior_period_value=prior,
                        unit=unit,
                        rag_status=rag,
                        business_unit=bu,
                        as_of_date=period_date,
                        source_system="seed_generator",
                        source_record_id=record_id,
                        translation_model="none",
                        translation_prompt_version="n/a",
                        translation_confidence=1.0,
                        human_reviewed_bool=False,
                        source_excerpt="<synthetic>",
                    )

                    session.add(CanonicalKPIRecord(**kpi.model_dump()))
                    rows_inserted += 1

    logger.info("Seeded %d canonical KPI rows.", rows_inserted)

    risks_inserted = _seed_risks(force=force)
    return rows_inserted + risks_inserted


# ---------------------------------------------------------------------------
# Script entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )
    n = generate_and_seed(force="--force" in sys.argv)
    print(f"\nDone — {n} rows written to the canonical KPI and risk register stores.")
