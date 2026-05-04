# LIMITATIONS

> **Honest scope of the AI translator and the Cockpit's overall design.**

This document exists because every responsible AI system — especially one
intended for board reporting — must publish what it does *not* do well.
Articulating limitations is a governance discipline, not a defect log.

---

## 1. Limitations of the AI Translator

### 1.1 Semantic ambiguity in source data

The translator maps any vendor format to the canonical KPI schema by reading
the source data and the data dictionary together. When the source data is
ambiguous — column headers like `severity_score` that could mean CVSS, EPSS,
or a vendor-proprietary score — the translator will:

- Make its best inference based on context
- Tag the row with a lower `translation_confidence`
- Route the row to the human-review queue if confidence falls below 0.85

The translator does not silently guess. It declares uncertainty.

### 1.2 Calculated metrics requiring business context

Some KPIs require business context the source data alone does not contain.
Example: **`p1_sla_attainment`** depends on the organization's SLA window
(7 days? 14 days? 30 days?). The translator cannot infer this from a CSV
of findings.

For these metrics, the user provides the business context once — in
`config/policy_thresholds.yaml`. The translator reads the config alongside
the source.

### 1.3 Long-form narrative source content

The translator handles structured and semi-structured data well: CSV, JSON,
tabular PDF exports, screenshots of dashboard panels. It is **not optimized
for**:

- Long policy documents requiring full reading and summarization
- Audit reports with embedded narrative that requires expert judgment
- Source files where the metric requires reconciling across multiple pages
  with no consistent table structure

For these cases, manual KPI entry through the Cockpit's UI is supported and
recommended.

### 1.4 Real-time or streaming data

The translator runs at **ingest time**, not at render time. This is a
deliberate architectural choice — see [`docs/governance.md`](docs/governance.md).

It means the Cockpit is not appropriate for:

- Sub-second SOC dashboards
- Live alert triage
- Streaming telemetry visualization

The Cockpit is a **board reporting tool**. For real-time, use a SIEM.

### 1.5 Vendor-specific quirks at scale

The translator handles a representative sample of any vendor's data well.
At very high volumes — millions of rows of raw findings — the right pattern
is to **upgrade the translation to a permanent adapter** (Phase 2 roadmap).
The Cockpit will identify high-volume sources and prompt the user.

### 1.6 Hallucination risk

Like all LLM outputs, translation can produce values that look plausible but
are wrong. The Cockpit mitigates this through layered controls:

| Control | What it does |
| --- | --- |
| `temperature=0` | Eliminates sampling variance |
| Pydantic validation | Rejects rows violating type or range constraints |
| Business-rule validator | Rejects values outside domain-specific bounds |
| Provenance enforcement | Rejects rows missing `source_record_id` or `source_excerpt` |
| Confidence scoring | Routes low-confidence rows to human review |
| Translation cache | Same input → same output, every time |
| Verbatim model output stored | Audit trail preserved alongside canonical row |

These controls do not eliminate the risk. They make the risk visible,
bounded, and auditable.

---

## 2. Limitations of the Canonical Schema

### 2.1 Twelve domains, not all domains

The canonical schema covers twelve KPI domains chosen for board relevance.
It does **not** currently include:

- DevSecOps / pipeline metrics
- Application security testing results
- Cloud security posture management at workload granularity
- OT / ICS security telemetry
- Privacy program metrics beyond DSAR turnaround

These can be added by extending the schema and the data dictionary. The
architecture supports the addition. v1 is intentionally focused.

### 2.2 Metric definitions are opinionated

The data dictionary takes a position on what each KPI means. A user whose
organization defines the same metric differently will need to either:

- Adjust the data dictionary to reflect their definition (and republish for
  their internal users), or
- Enter an organization-specific interpretation in the metric notes field

Neutral, fully customizable metric definitions are explicitly **not** the
goal. Board reporting requires opinionation.

---

## 3. Limitations of the Cockpit (UI / UX)

### 3.1 Single-tenant by design

The Cockpit assumes one organization, one user identity, one data store.
Multi-tenant separation, RBAC, and SSO are out of scope for v1.

### 3.2 No incident workflow

The Cockpit displays incident KPIs but does not manage incidents. No
ticketing, no playbooks, no automated containment. For incident workflow,
integrate with your existing IR platform.

### 3.3 No alerting

The Cockpit does not raise alerts when KPIs go red. It is a reporting
surface, not a monitoring surface. Users are expected to consult the
Cockpit on a defined cadence (weekly, monthly, quarterly).

### 3.4 PDF aesthetics are opinionated

The board PDF uses a fixed design language — typography, color palette,
section structure. Customization is limited to logo and organization name
in v1. Full theming is a Phase 2 item.

---

## 4. Limitations of the AI Narrative Engine

### 4.1 Voice calibration

The narrative engine is prompted in an executive voice — direct, board-tone,
no fluff. It will occasionally produce phrasing that needs human editing
before publication. The Board View clearly marks AI-generated commentary
and provides an inline edit pane.

### 4.2 No causal claims

The narrative engine reports *what* changed and provides *plausible
contextual framing*. It does **not** assert causation. A statement like
"phishing click rate dropped because of the new training program" is not
something the engine will produce — only the human author can make that
claim with confidence.

### 4.3 Recommendations are heuristic, not prescriptive

When the engine suggests investment priorities, it draws on patterns from
the canonical data. It does not know the organization's budget, political
constraints, or strategic priorities. Recommendations are inputs to a human
decision, not the decision itself.

---

## 5. Limitations Disclosure on Output

Every PDF board packet generated by the Cockpit includes a footer line:

> *"Sections marked with the AI badge were drafted by the AI narrative
> engine. KPI values were translated from source data by an AI ingest
> layer; rows below confidence threshold were human-reviewed."*

This disclosure is not optional. It is enforced by the PDF service.

---

## 6. What This Document Is

This document is a governance artifact, not a marketing surface. It exists
to give a reviewing CISO, a recruiter, a board member, or an auditor a clear
view of what the Cockpit can and cannot do. Updating this document is part
of every sprint close-out.

If you find a limitation not listed here, please open an issue. Honest
limitation disclosure is a feature.

---

*Maintained by Sitaram Mandalaparti. Last updated 2026-05-03.*
