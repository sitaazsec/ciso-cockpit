# CISO Cockpit — Data Dictionary

> **Version:** 1.0
> **Author:** Sitaram Mandalaparti
> **Status:** Sprint 0 baseline — authoritative contract for the AI translator
> **Last updated:** 2026-05-03

---

## Purpose

This document is the executable contract between the CISO Cockpit's AI
translation layer and the canonical KPI schema. When the AI translator
encounters a vendor export, it reads this document alongside the source data
to determine which source fields map to which canonical fields, how to compute
derived values, and what confidence level to assign.

Every metric definition in this document corresponds to exactly one entry in
`config/rag_thresholds.yaml` and one column group in the canonical store.
If a definition here conflicts with the YAML, this document is authoritative
for semantics; the YAML is authoritative for thresholds.

---

## Canonical Row Structure

Every row stored in the Cockpit database carries the following fields:

| Field | Type | Required | Description |
|---|---|---|---|
| `domain` | string | ✓ | One of the twelve NIST CSF 2.0-aligned KPI domains (see below) |
| `metric_name` | string | ✓ | Stable snake_case identifier — never changes once in production |
| `value` | float | ✓ | The measured value for this period |
| `target` | float | ✓ | The organizational target for this metric |
| `prior_period_value` | float | — | Value from the immediately preceding period; null for the first data point |
| `unit` | string | ✓ | One of: `pct`, `count`, `days`, `hours`, `score`, `index` |
| `rag_status` | string | ✓ | `green`, `amber`, or `red` — derived from `config/rag_thresholds.yaml` |
| `business_unit` | string | ✓ | One of the eight configured organizational units |
| `as_of_date` | date | ✓ | The date this measurement was recorded (typically month-end) |
| `source_system` | string | ✓ | Origin system identifier (e.g., `qualys`, `crowdstrike`) |
| `source_record_id` | string | ✓ | Unique identifier for this record in the source system |
| `translation_model` | string | ✓ | AI model that performed the translation, or `none` |
| `translation_prompt_version` | string | ✓ | Version tag of the translation prompt used |
| `translation_confidence` | float | ✓ | 0.0–1.0; rows below 0.85 go to human review queue |
| `human_reviewed_bool` | bool | ✓ | Whether a human has verified this row against the source |
| `source_excerpt` | string | ✓ | Verbatim text from the source record that produced this value |

**Business units:** Corporate · Engineering · Technology · Finance · Sales · Operations · Supply Chain · Legal

---

## Instructions for the AI Translator

When translating a source document into canonical rows, apply these rules:

1. **One row per metric per business unit per period.** If the source contains
   data at a finer grain (e.g., per-team or per-host), aggregate to the
   business-unit level before emitting a row.

2. **Never infer a value you cannot support with a source excerpt.** If you
   cannot identify a source field that maps to a canonical metric, omit the
   row rather than guessing. Set `translation_confidence` below 0.85 and
   include a note in `source_excerpt` describing the ambiguity.

3. **Set `rag_status` by computing value against the thresholds in
   `config/rag_thresholds.yaml`.** Do not invent a status. If the config
   entry is missing, emit `amber` and flag the gap.

4. **Populate `source_record_id` with the most specific identifier available**
   in the source — a row ID, a scan ID, a report page reference, or a hash
   of the source row. Never leave it generic.

5. **`source_excerpt` must be a verbatim quote** (not a paraphrase) from the
   source data — the exact cell value, JSON fragment, or sentence that
   produced the translated value. This is the audit anchor.

6. **When a metric requires business context** (e.g., SLA window for P1 patch
   attainment), read `config/policy_thresholds.yaml`. If the file is not
   present, emit the row with confidence 0.7 and note the missing context
   in `source_excerpt`.

---

## Domain 1 — Asset & Inventory
*NIST CSF Function: Identify*

### `asset_coverage_pct`
**Definition:** The percentage of known managed assets that have a current,
validated record in the asset inventory system. "Current" means the record
was confirmed or updated within the last 30 days.

**Unit:** `pct` (0–100)
**Direction:** Higher is better
**Target:** 98%
**RAG thresholds:** Green ≥ 95% · Amber 85–94% · Red < 85%

**Computation:** `(assets with current inventory record / total known managed assets) × 100`

**Source mapping notes:**
- *Qualys CMDB:* `assets_tracked / assets_discovered × 100`
- *Tanium:* Use the "Asset Coverage" report; value is directly exported
- *Manual:* Count from CMDB against network discovery scan output

**AI translator guidance:** If the source reports raw counts rather than a
percentage, divide and multiply by 100. If "current" is defined differently
in the source (e.g., 90-day window), adjust and note in `source_excerpt`.

---

### `shadow_it_count`
**Definition:** The number of unsanctioned applications, cloud services, or
devices detected in the environment that are not present in the approved
asset inventory.

**Unit:** `count`
**Direction:** Lower is better
**Target:** 0
**RAG thresholds:** Green ≤ 5 · Amber 6–20 · Red > 20

**Computation:** Direct count from cloud access security broker (CASB) or
network discovery tool of assets not matching the approved inventory list.

**Source mapping notes:**
- *Netskope / Zscaler:* "Unsanctioned App Instances" or "Shadow IT Events"
- *Qualys:* Unmanaged host count from network scan vs. CMDB

---

## Domain 2 — Risk Posture
*NIST CSF Function: Identify*

### `composite_risk_index`
**Definition:** A weighted composite score (0–100) representing the
organization's overall cyber risk posture. Higher values indicate greater
risk. The score is computed from: open critical/high findings (40%),
mean age of top risks (30%), and coverage gaps across the twelve domains
(30%).

**Unit:** `index` (0–100)
**Direction:** Lower is better
**Target:** 20
**RAG thresholds:** Green ≤ 25 · Amber 26–50 · Red > 50

**Computation:** See `docs/methodology.md` for the full algorithm. For
AI translation, this metric is typically computed by the Cockpit itself from
constituent KPIs — do not attempt to map it from a vendor export unless the
vendor explicitly provides a composite risk score.

**AI translator guidance:** If the source provides a proprietary risk score,
map it proportionally to 0–100 and set confidence ≤ 0.80. Note the source
scale in `source_excerpt`.

---

### `top_risks_aging_days`
**Definition:** The average age in days of the five highest-severity open
risks in the risk register, measured from date of identification to today.

**Unit:** `days`
**Direction:** Lower is better
**Target:** 30 days
**RAG thresholds:** Green ≤ 30 · Amber 31–90 · Red > 90

**Source mapping notes:**
- *Risk registers (OneTrust, Prevalent, ServiceNow):* Sort by severity, take
  top 5, average their `days_open` or compute from `identified_date` to today.
- Exclude risks classified as "accepted" unless their acceptance has expired.

---

## Domain 3 — Governance & Policy
*NIST CSF Function: Govern*

### `policy_freshness_pct`
**Definition:** The percentage of information security policies that have been
formally reviewed, approved, and dated within the last 12 months.

**Unit:** `pct` (0–100)
**Direction:** Higher is better
**Target:** 95%
**RAG thresholds:** Green ≥ 90% · Amber 75–89% · Red < 75%

**Computation:** `(policies reviewed within 12 months / total active policies) × 100`

**Source mapping notes:**
- *SharePoint / Confluence GRC pages:* Requires parsing policy metadata
  (last approved date). This metric benefits from manual entry if automated
  extraction is ambiguous.

---

### `exception_backlog_count`
**Definition:** The number of open policy exceptions that have been requested
and are awaiting review, approval, or remediation. Does not include
exceptions already approved and within their validity window.

**Unit:** `count`
**Direction:** Lower is better
**Target:** 0
**RAG thresholds:** Green ≤ 5 · Amber 6–15 · Red > 15

---

## Domain 4 — Identity & Access
*NIST CSF Function: Protect*

### `mfa_coverage_pct`
**Definition:** The percentage of user accounts (human identities) that have
multi-factor authentication enrolled and enforced — not merely available.
Excludes service accounts unless policy requires MFA for them.

**Unit:** `pct` (0–100)
**Direction:** Higher is better
**Target:** 100%
**RAG thresholds:** Green ≥ 98% · Amber 90–97% · Red < 90%

**Source mapping notes:**
- *Azure AD / Entra ID:* MFA Registration report → `registered / total × 100`
- *Okta:* Factors report filtered to "enrolled" and "enforced" states

---

### `privileged_account_hygiene_pct`
**Definition:** The percentage of privileged accounts (admin, service, shared,
and break-glass accounts) that satisfy all three hygiene requirements:
(1) reviewed and recertified within 90 days, (2) password rotated within
policy window, (3) access scoped to least-privilege per documented need.

**Unit:** `pct` (0–100)
**Direction:** Higher is better
**Target:** 100%
**RAG thresholds:** Green ≥ 95% · Amber 80–94% · Red < 80%

---

### `orphaned_accounts_count`
**Definition:** Active user or service accounts with no associated active
employee, contractor, or authorized service record in the identity directory.
An account is orphaned if the associated person has been offboarded and the
account has not been disabled or deleted within the policy window (default: 24 hours).

**Unit:** `count`
**Direction:** Lower is better
**Target:** 0
**RAG thresholds:** Green ≤ 3 · Amber 4–10 · Red > 10

---

## Domain 5 — Vulnerability Management
*NIST CSF Function: Protect*

### `kev_exposure_count`
**Definition:** The number of vulnerabilities in the environment that appear on
the CISA Known Exploited Vulnerabilities (KEV) catalog and are unpatched.
Any non-zero value here is a material risk signal — these vulnerabilities have
confirmed, active exploitation in the wild.

**Unit:** `count`
**Direction:** Lower is better
**Target:** 0
**RAG thresholds:** Green = 0 · Amber 1–3 · Red > 3

**Source mapping notes:**
- *Qualys:* Filter findings by CVE against current CISA KEV catalog. Count
  unique CVEs with at least one affected host in "active" state.
- *Tenable.io:* Use the "CISA Known Exploited" plugin filter. Count unique
  plugin IDs, not host instances.

**AI translator guidance:** Always cross-reference the CVE list against the
current CISA KEV catalog. Do not count patched or mitigated items.

---

### `p1_sla_attainment_pct`
**Definition:** The percentage of Priority-1 (critical-severity) vulnerability
findings remediated within the organization's defined SLA window. The SLA
window is defined in `config/policy_thresholds.yaml` (default: 14 days from
discovery date).

**Unit:** `pct` (0–100)
**Direction:** Higher is better
**Target:** 100%
**RAG thresholds:** Green ≥ 95% · Amber 80–94% · Red < 80%

**Computation:**
`(P1 findings closed within SLA / total P1 findings opened in period) × 100`

---

### `vuln_mttr_days`
**Definition:** Mean time to remediate, measured in calendar days from
vulnerability discovery (first scan detection) to confirmed closure (re-scan
clean or accepted exception). Calculated across all severity levels with
P1/P2 findings weighted 3× in the mean.

**Unit:** `days`
**Direction:** Lower is better
**Target:** 7 days
**RAG thresholds:** Green ≤ 14 · Amber 15–30 · Red > 30

---

## Domain 6 — Endpoint Security
*NIST CSF Function: Protect*

### `edr_coverage_pct`
**Definition:** The percentage of managed endpoints (workstations, servers,
cloud workloads where applicable) with an active, communicating EDR agent
deployed. "Active" means the agent reported a heartbeat within the last 24
hours and is not in a degraded or disabled state.

**Unit:** `pct` (0–100)
**Direction:** Higher is better
**Target:** 100%
**RAG thresholds:** Green ≥ 98% · Amber 90–97% · Red < 90%

---

### `agent_health_pct`
**Definition:** Among endpoints with an EDR agent deployed, the percentage
where the agent is reporting healthy status — not degraded, tampered,
out-of-date (policy version), or disconnected.

**Unit:** `pct` (0–100)
**Direction:** Higher is better
**Target:** 100%
**RAG thresholds:** Green ≥ 95% · Amber 85–94% · Red < 85%

---

### `isolation_count`
**Definition:** The number of endpoints placed in network isolation by the
EDR platform during the period, either automatically (policy-triggered) or
manually by an analyst. Elevated counts signal active threat activity or
investigation — not a remediation success metric.

**Unit:** `count`
**Direction:** Lower is better
**Target:** 0
**RAG thresholds:** Green ≤ 2 · Amber 3–10 · Red > 10

---

## Domain 7 — Data Protection
*NIST CSF Function: Protect*

### `dlp_events_count`
**Definition:** Confirmed DLP policy violations in the period — events where
the DLP platform determined that sensitive data was being mishandled (attempted
exfiltration, unauthorized transfer, or policy breach). Informational alerts
and false positives are excluded; this is the post-triage count.

**Unit:** `count`
**Direction:** Lower is better
**Target:** 0
**RAG thresholds:** Green ≤ 10 · Amber 11–50 · Red > 50

**AI translator guidance:** Distinguish between "violations" (confirmed policy
breaches) and "alerts" (all detections before review). Map only confirmed
violations. If the source does not distinguish, set confidence ≤ 0.75.

---

### `encryption_coverage_pct`
**Definition:** The percentage of data assets — endpoints (full-disk),
cloud storage buckets, and production databases — where encryption at rest
is confirmed active and policy-compliant.

**Unit:** `pct` (0–100)
**Direction:** Higher is better
**Target:** 100%
**RAG thresholds:** Green ≥ 99% · Amber 95–98% · Red < 95%

---

### `dsar_turnaround_days`
**Definition:** The average calendar days elapsed between receipt of a Data
Subject Access Request (DSAR) and delivery of a complete, verified response
to the requester. The regulatory ceiling is 30 days (GDPR Article 12).
The Green threshold of 20 days provides an 10-day operational buffer.

**Unit:** `days`
**Direction:** Lower is better
**Target:** 15 days
**RAG thresholds:** Green ≤ 20 · Amber 21–28 · Red > 28

---

## Domain 8 — Threat Detection
*NIST CSF Function: Detect*

### `mttd_hours`
**Definition:** Mean time to detect a security incident, measured in hours from
the earliest artifact or indicator (log entry, alert, threat intel match) to
formal incident declaration. Calculated across all confirmed incidents in
the period.

**Unit:** `hours`
**Direction:** Lower is better
**Target:** 8 hours
**RAG thresholds:** Green ≤ 24 · Amber 25–72 · Red > 72

---

### `alert_volume_count`
**Definition:** Total actionable security alerts generated by detection systems
in the period, after deduplication and suppression of known-good baselines.
A downward trend over time indicates SOC tuning maturity and reduced signal
noise. An upward spike may indicate a new threat wave or a tuning regression.

**Unit:** `count`
**Direction:** Lower is better
**Target:** 300 per month
**RAG thresholds:** Green ≤ 500 · Amber 501–2,000 · Red > 2,000

---

### `false_positive_rate_pct`
**Definition:** The percentage of security alerts that, upon analyst
investigation, required no action — confirmed as benign or misconfigured
detections. This is the primary proxy for detection quality and tuning maturity.

**Unit:** `pct` (0–100)
**Direction:** Lower is better
**Target:** 5%
**RAG thresholds:** Green ≤ 10% · Amber 11–25% · Red > 25%

---

## Domain 9 — Incident Response
*NIST CSF Function: Respond*

### `mttr_hours`
**Definition:** Mean time to remediate (contain and eradicate) a confirmed
security incident, measured in hours from incident declaration to confirmed
containment. Calculated across all incidents in the period. Severity-1
incidents are weighted 3× in the mean.

**Unit:** `hours`
**Direction:** Lower is better
**Target:** 2 hours
**RAG thresholds:** Green ≤ 4 · Amber 5–24 · Red > 24

---

### `sev1_count`
**Definition:** The count of Severity-1 (business-impacting) security incidents
declared in the period. Severity-1 is defined as: confirmed breach, ransomware
deployment, data exfiltration, or any event requiring executive or board
notification.

**Unit:** `count`
**Direction:** Lower is better
**Target:** 0
**RAG thresholds:** Green ≤ 1 · Amber 2–3 · Red > 3

---

### `post_incident_actions_open`
**Definition:** The number of action items identified in post-incident reviews
that remain open and unresolved. These represent systemic gaps that the
incident exposed and that the organization has committed to addressing.

**Unit:** `count`
**Direction:** Lower is better
**Target:** 0
**RAG thresholds:** Green ≤ 3 · Amber 4–10 · Red > 10

---

## Domain 10 — Recovery & Resilience
*NIST CSF Function: Recover*

### `rto_attainment_pct`
**Definition:** The percentage of disaster recovery exercises in which the
defined Recovery Time Objective (RTO) was met or beaten. The RTO is the
maximum tolerable downtime for a given system, as documented in the BCP.

**Unit:** `pct` (0–100)
**Direction:** Higher is better
**Target:** 100%
**RAG thresholds:** Green ≥ 95% · Amber 85–94% · Red < 85%

---

### `rpo_attainment_pct`
**Definition:** The percentage of DR exercises in which the defined Recovery
Point Objective (RPO) was met — meaning the recovered system state was within
the maximum tolerable data loss window documented in the BCP.

**Unit:** `pct` (0–100)
**Direction:** Higher is better
**Target:** 100%
**RAG thresholds:** Green ≥ 95% · Amber 85–94% · Red < 85%

---

### `bcp_test_pass_rate_pct`
**Definition:** The percentage of BCP test scenarios (tabletop, functional, or
full-scale exercises) that were completed without a critical exception in the
period. An exception is defined as: failure to meet RTO/RPO, a process
gap requiring emergency workaround, or a personnel/contact gap.

**Unit:** `pct` (0–100)
**Direction:** Higher is better
**Target:** 100%
**RAG thresholds:** Green ≥ 90% · Amber 75–89% · Red < 75%

---

## Domain 11 — Third-Party Risk
*NIST CSF Function: Govern*

### `vendor_attestation_freshness_pct`
**Definition:** The percentage of active Tier 1 and Tier 2 vendors with a
current security attestation on file — defined as an SOC 2 Type II report,
ISO 27001 certificate, or completed vendor security questionnaire dated
within the last 12 months.

**Unit:** `pct` (0–100)
**Direction:** Higher is better
**Target:** 95%
**RAG thresholds:** Green ≥ 90% · Amber 75–89% · Red < 75%

---

### `high_risk_vendor_count`
**Definition:** The number of active vendors classified as high-risk (Tier 1
or Tier 2 with critical data access or production system integration) that
have unresolved residual risk items — meaning the vendor has not provided
acceptable remediation evidence for identified gaps.

**Unit:** `count`
**Direction:** Lower is better
**Target:** 0
**RAG thresholds:** Green ≤ 3 · Amber 4–8 · Red > 8

---

### `residual_risk_score`
**Definition:** A weighted composite score (0–100) representing the net
security risk remaining in the active vendor portfolio after considering
controls, contractual protections, and mitigation actions. Derived from
Tier classification (weight: 40%), finding severity (40%), and days
outstanding (20%).

**Unit:** `score` (0–100)
**Direction:** Lower is better
**Target:** 15
**RAG thresholds:** Green ≤ 20 · Amber 21–40 · Red > 40

---

## Domain 12 — Human Risk & Awareness
*NIST CSF Function: Protect*

### `phish_click_rate_pct`
**Definition:** The percentage of simulated phishing emails sent during the
period that resulted in a user click, credential entry, or attachment execution.
Measured across all phishing simulation campaigns run in the period.

**Unit:** `pct` (0–100)
**Direction:** Lower is better
**Target:** 2%
**RAG thresholds:** Green ≤ 3% · Amber 4–8% · Red > 8%

**Seasonal note:** Click rates historically spike in October–December (Q4)
due to increased lure volume (holiday themes, year-end urgency). A Q4 rise
is expected; the key signal is whether contextual training drives the rate
back below baseline within 60 days of Q4.

---

### `phish_report_rate_pct`
**Definition:** The percentage of simulated phishing emails reported by users
to the security team (via the "Report Phishing" button or equivalent process).
A rising report rate is a stronger positive signal than a declining click rate —
it indicates users are actively engaged, not merely compliant.

**Unit:** `pct` (0–100)
**Direction:** Higher is better
**Target:** 40%
**RAG thresholds:** Green ≥ 30% · Amber 15–29% · Red < 15%

---

### `security_training_completion_pct`
**Definition:** The percentage of employees required to complete mandatory
security awareness training who have completed all assigned modules in the
current training cycle. Completion is confirmed at the individual module level,
not the course level.

**Unit:** `pct` (0–100)
**Direction:** Higher is better
**Target:** 100%
**RAG thresholds:** Green ≥ 95% · Amber 85–94% · Red < 85%

---

## Version history

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-05-03 | Sprint 0 baseline — 33 KPIs across 12 domains |

---

*This document is maintained alongside the codebase. Every sprint that adds,
removes, or redefines a metric must update this document and the corresponding
entry in `config/rag_thresholds.yaml`. The AI translator is re-prompted with
the current version at each ingest run.*
