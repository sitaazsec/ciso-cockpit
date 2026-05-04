# CISO Cockpit

> **An executive cybersecurity dashboard that speaks the language of the board — and ingests data from any source through an AI translation layer.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![Built with Plotly Dash](https://img.shields.io/badge/built%20with-Plotly%20Dash-3F4F75)](https://dash.plotly.com/)
[![AI by Claude](https://img.shields.io/badge/AI-Claude-D97757)](https://www.anthropic.com/)
[![Architecture: AI-First Ingest](https://img.shields.io/badge/architecture-AI--First%20Ingest-7C3AED)](docs/governance.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

<!-- Replace with hero GIF once Sprint 5 is complete -->
<!-- ![CISO Cockpit Demo](docs/screenshots/hero.gif) -->

---

## Why this project exists

Most security dashboards stop at charts. Boards don't think in charts —
they think in risk, in trend, in dollars, in confidence. The CISO Cockpit
is built for that audience.

It unifies twelve KPI domains across the **NIST CSF 2.0** functions, layers
an AI-driven narrative engine on top, and exports a board-ready PDF packet
on demand. Every design choice — from the data contract to the typography —
is made for an audience that has thirty seconds to absorb the picture.

> *"I don't just run security — I report it the way the board needs to consume it."*

---

## The architecture: AI-First, Adapter-Optimized, MCP-Augmented Ingestion

The Cockpit is built for the **post-adapter era**. Rather than maintaining
vendor-specific connectors for Qualys, Tenable, Tanium, CrowdStrike,
SentinelOne, OneTrust, Prevalent, and the rest — the Cockpit uses an AI
translation layer that maps **any source** to a canonical KPI schema.

```mermaid
flowchart TB
    subgraph Sources["Any source the user has"]
        CSV[CSV / Excel]
        JSON[JSON / API]
        PDF[PDF reports]
        API[Vendor API]
    end

    Sources --> AI[AI Translator<br/>Claude]
    AI --> VAL[Pydantic Validator<br/>+ Business Rules]
    VAL --> CACHE[Translation Cache<br/>+ Review Queue]
    CACHE --> DB[(Canonical KPI Store<br/>SQLite / DuckDB)]
    DB --> COCKPIT[Cockpit UI<br/>Charts · Heatmap · Drill-downs]
    DB --> NARR[Narrative Service<br/>Claude]
    NARR --> BOARD[Board View]
    COCKPIT --> BOARD
    BOARD --> PDF_OUT[WeasyPrint<br/>Board Packet PDF]
```

### Three architectural commitments

1. **Translate at ingest, never at render.** The AI runs once when a source
   is loaded. Charts, narrative, and PDF are deterministic Python reading
   canonical rows. A board packet generated Monday is identical to Friday's.

2. **Govern every translation.** Each canonical row carries provenance:
   `source_system`, `translation_model`, `prompt_version`, `confidence`,
   `human_reviewed`. Audit trail is non-negotiable.

3. **Hybrid roadmap.** Once a translation pattern stabilizes, the Cockpit can
   emit a permanent Python adapter for that source — future ingests skip the
   model entirely. MCP becomes an optional analyst overlay in v2.

Full governance model: [`docs/governance.md`](docs/governance.md). Honest
scope of what the AI translator does and doesn't do well:
[`LIMITATIONS.md`](LIMITATIONS.md).

---

## What it demonstrates

The codebase is engineered to evidence six executive qualities without a
single bullet point on a résumé:

| Quality | How the project proves it |
| --- | --- |
| **Architectural thinking** | Clean separation of UI, API, services, models, and ingest — not a single-file blob |
| **Data discipline** | Pydantic v2 schemas, validated KPI contracts, executable data dictionary |
| **Communication-first design** | AI narrative engine + Board View + auto-generated PDF packet |
| **Operational maturity** | Docker, pytest, pre-commit hooks, reproducible builds |
| **AI fluency** | Claude integrated as a first-class architectural component, not an afterthought |
| **AI governance** | Provenance, confidence scoring, human-review queue, redaction — designed in, not bolted on |

---

## Quick start

```bash
git clone https://github.com/sitaaz/ciso-cockpit.git
cd ciso-cockpit
cp .env.example .env          # add your ANTHROPIC_API_KEY
docker-compose up
```

Open `http://localhost:8050`. The dashboard ships with twenty-four months
of realistic synthetic data — no real telemetry, no setup friction.

To try the AI translator with your own data, drop any CSV, JSON, or PDF
into the **Ingest** page. Sample files from Qualys, Tenable, and a
hand-built spreadsheet are included under `data/samples/`.

---

## What you'll see

| View | Purpose |
| --- | --- |
| **Overview** | Twelve KPI tiles, RAG status, prior-period deltas, sparklines |
| **Function pages** | Identify, Protect, Detect, Respond, Recover, Govern — each with drill-downs |
| **Risk heatmap** | Likelihood × impact with click-through to the risk register |
| **Ingest** | Drag any vendor file → AI translates → canonical rows with confidence and provenance |
| **Board View** | Print-optimized single-page layout with AI-generated executive commentary |
| **PDF packet** | Cover page, executive summary, top-5 risks, recommendations — downloadable |

<!-- Screenshots populated during Sprint 5 -->
<!-- ![Overview](docs/screenshots/overview.png) -->
<!-- ![Ingest](docs/screenshots/ingest.png) -->
<!-- ![Board View](docs/screenshots/board_view.png) -->

---

## The twelve KPI domains

Aligned to NIST CSF 2.0:

1. Asset & Inventory · 2. Risk Posture · 3. Governance & Policy ·
4. Identity & Access · 5. Vulnerability Management · 6. Endpoint Security ·
7. Data Protection · 8. Threat Detection · 9. Incident Response ·
10. Recovery & Resilience · 11. Third-Party Risk · 12. Human Risk & Awareness

Every canonical KPI row carries: `value`, `target`, `prior_period`,
`unit`, `rag_status`, `business_unit`, `as_of_date`, plus full translation
provenance: `source_system`, `source_record_id`, `translation_model`,
`translation_prompt_version`, `translation_confidence`, `human_reviewed`,
`source_excerpt`.

Full definitions in [`docs/data_dictionary.md`](docs/data_dictionary.md) —
the same document the AI translator reads as its contract.

---

## The AI layers

The Cockpit uses Claude in two distinct roles, each governed differently:

**1. AI Translator (ingest layer).** Reads any source format, maps to the
canonical schema, emits validated rows with confidence scoring. Runs once at
ingest. Cached. Audited. Human-reviewable.

**2. AI Narrative Engine (presentation layer).** Reads canonical KPI deltas
and produces executive commentary in board-ready voice. Powers the Overview
narrative, per-function quarterly commentary, and the PDF cover memo.
Cached by data hash.

Methodology: [`docs/methodology.md`](docs/methodology.md). Governance:
[`docs/governance.md`](docs/governance.md).

---

## Tech stack

Python 3.11 · Plotly Dash · FastAPI · Pydantic v2 · SQLAlchemy · SQLite /
DuckDB · Faker · NumPy · Anthropic Python SDK · WeasyPrint · uv · Docker ·
pytest · ruff · black · mypy.

---

## Project status

| Sprint | Scope | Status |
| --- | --- | --- |
| 0 | Foundation, schemas, seed data | In progress |
| 1 | Core dashboard | Planned |
| 2 | AI ingest layer | Planned |
| 3 | Drill-downs and interactivity | Planned |
| 4 | Board View and AI narrative | Planned |
| 5 | Polish, Docker, portfolio lift | Planned |

Full plan: [`PROJECT_PLAN.md`](PROJECT_PLAN.md).

---

## Out of scope (deliberately)

The Cockpit is a **board communication tool**, not a SOC console. It does
not ingest live telemetry, run alerting, or manage incident workflow. It
does not yet include an MCP live-query overlay (Phase 2). Scope discipline
is itself part of the executive signal — knowing what *not* to build is a
leadership skill.

Honest enumeration of where the AI translator falls short:
[`LIMITATIONS.md`](LIMITATIONS.md).

---

## Roadmap

- **Phase 2: AI-generated adapters** — proven translation patterns become
  permanent Python adapters; long-tail flexibility plus hot-path determinism
- **Phase 2: MCP analyst overlay** — optional ad-hoc query mode, never
  feeds the board view
- Compliance posture overlay (SOC 2, ISO 27001, PCI DSS)
- Risk register with full ownership and remediation tracking
- Confluence and SharePoint embeddable widgets
- Weekly KRI digest delivered via Slack

---

## About the author

**Sitaram Mandalaparti** — Information Security & GRC Leader. CISSP, CISM,
CISA, CRISC, CDPSE. Eighteen years across Security, GRC, and IT
architecture; current focus on board-readiness, AI governance, and the
intersection of security strategy with executive communication.

Connect: [LinkedIn](https://linkedin.com/in/sitaaz) · [Email](mailto:sitaazsec@gmail.com)

---

## License

MIT. Use it, fork it, build on it.
