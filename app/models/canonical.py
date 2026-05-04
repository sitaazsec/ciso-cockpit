"""
Canonical KPI contract for the CISO Cockpit.

Every data row — regardless of its source system, file format, or ingest path —
must satisfy this schema before it enters the database. The dashboard, narrative
engine, and PDF service consume only this shape and know nothing about the
source system. This separation is the architectural commitment that makes the
Cockpit source-agnostic.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Literal, Optional

import yaml
from pydantic import BaseModel, Field, field_validator

# ---------------------------------------------------------------------------
# RAG threshold config — loaded once at module import
# ---------------------------------------------------------------------------

_CONFIG_PATH = Path(__file__).parents[2] / "config" / "rag_thresholds.yaml"


def _load_rag_config() -> dict:
    if not _CONFIG_PATH.exists():
        return {}
    with open(_CONFIG_PATH, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


_RAG_CONFIG: dict = _load_rag_config()


def compute_rag_status(metric_name: str, value: float) -> Literal["green", "amber", "red"]:
    """
    Derive RAG status for a single metric value using the thresholds defined
    in config/rag_thresholds.yaml.

    Returns "amber" for any metric not found in the config — a conservative
    default that surfaces gaps rather than masking them.
    """
    cfg = _RAG_CONFIG.get(metric_name)
    if cfg is None:
        return "amber"

    direction = cfg.get("direction", "higher_is_better")

    if direction == "higher_is_better":
        if value >= cfg["green_above"]:
            return "green"
        if value >= cfg["amber_above"]:
            return "amber"
        return "red"
    else:  # lower_is_better
        if value <= cfg["green_below"]:
            return "green"
        if value <= cfg["amber_below"]:
            return "amber"
        return "red"


def get_metric_target(metric_name: str) -> Optional[float]:
    """Return the configured target value for a metric, or None if unknown."""
    cfg = _RAG_CONFIG.get(metric_name)
    return float(cfg["target"]) if cfg and "target" in cfg else None


# ---------------------------------------------------------------------------
# Controlled vocabulary
# ---------------------------------------------------------------------------

VALID_DOMAINS: frozenset[str] = frozenset(
    {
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
    }
)

VALID_BUSINESS_UNITS: frozenset[str] = frozenset(
    {
        "Corporate",
        "Engineering",
        "Technology",
        "Finance",
        "Sales",
        "Operations",
        "Supply Chain",
        "Legal",
    }
)

VALID_UNITS: frozenset[str] = frozenset(
    {"pct", "count", "days", "hours", "score", "index"}
)


# ---------------------------------------------------------------------------
# CanonicalKPI — the central data contract
# ---------------------------------------------------------------------------


class CanonicalKPI(BaseModel):
    """
    The data contract every KPI row must satisfy before entering the Cockpit store.

    All ingest paths — AI translator, seed generator, manual entry — produce rows
    in this shape. The dashboard, narrative engine, and PDF service read only this
    shape. The contract has two sections:

    Core measurement:  what was measured, when, for whom, and against what target.
    Provenance:        where the data originated, how it was translated, and whether
                       a human has reviewed the translation.

    Provenance is non-optional. A row with incomplete provenance is rejected.
    """

    model_config = {"frozen": True}

    # ── Core measurement ──────────────────────────────────────────────────────

    domain: str = Field(
        ...,
        description="One of the twelve NIST CSF 2.0-aligned KPI domains.",
    )
    metric_name: str = Field(
        ...,
        min_length=1,
        description="Stable snake_case identifier matching a config/rag_thresholds.yaml entry.",
    )
    value: float = Field(
        ...,
        description="Measured value for this period.",
    )
    target: float = Field(
        ...,
        description="Organizational target for this metric.",
    )
    prior_period_value: Optional[float] = Field(
        None,
        description="Value from the immediately preceding period. Null for the first data point.",
    )
    unit: str = Field(
        ...,
        description="Unit of measure: pct | count | days | hours | score | index.",
    )
    rag_status: Literal["green", "amber", "red"] = Field(
        ...,
        description="RAG status derived from config/rag_thresholds.yaml at ingest time.",
    )
    business_unit: str = Field(
        ...,
        description="Organizational unit this measurement belongs to.",
    )
    as_of_date: date = Field(
        ...,
        description="The date this measurement was recorded (typically the last day of the period).",
    )

    # ── Provenance — mandatory for every row ─────────────────────────────────

    source_system: str = Field(
        ...,
        min_length=1,
        description=(
            "Origin system identifier. Examples: 'qualys', 'crowdstrike', "
            "'tenable', 'seed_generator', 'manual'."
        ),
    )
    source_record_id: str = Field(
        ...,
        min_length=1,
        description="Unique identifier for this record in the source system.",
    )
    translation_model: str = Field(
        ...,
        min_length=1,
        description="AI model used for translation. Use 'none' for direct/seed data.",
    )
    translation_prompt_version: str = Field(
        ...,
        min_length=1,
        description="Version tag of the translation prompt. Use 'n/a' for direct/seed data.",
    )
    translation_confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description=(
            "Translation confidence score (0.0–1.0). "
            "Set to 1.0 for seed and direct-entry rows. "
            "Rows below 0.85 are routed to the human review queue."
        ),
    )
    human_reviewed_bool: bool = Field(
        ...,
        description="True if a human has verified this translation against the source record.",
    )
    source_excerpt: str = Field(
        ...,
        min_length=1,
        description=(
            "Verbatim excerpt from the source record that produced this KPI value. "
            "Set to '<synthetic>' for seed data. Never empty — absence of an excerpt "
            "is a governance failure."
        ),
    )

    # ── Field validators ─────────────────────────────────────────────────────

    @field_validator("domain")
    @classmethod
    def domain_must_be_recognized(cls, v: str) -> str:
        if v not in VALID_DOMAINS:
            raise ValueError(
                f"Unknown domain '{v}'. Valid domains: {sorted(VALID_DOMAINS)}"
            )
        return v

    @field_validator("business_unit")
    @classmethod
    def business_unit_must_be_recognized(cls, v: str) -> str:
        if v not in VALID_BUSINESS_UNITS:
            raise ValueError(
                f"Unknown business_unit '{v}'. Valid units: {sorted(VALID_BUSINESS_UNITS)}"
            )
        return v

    @field_validator("unit")
    @classmethod
    def unit_must_be_recognized(cls, v: str) -> str:
        if v not in VALID_UNITS:
            raise ValueError(
                f"Unknown unit '{v}'. Valid units: {sorted(VALID_UNITS)}"
            )
        return v
