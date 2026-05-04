# CISO Cockpit — Project Plan

> **Author:** Sitaram Mandalaparti
> **Status:** Sprint 0 — Foundation
> **Last updated:** 2026-05-03
> **Architecture:** AI-First, Adapter-Optimized, MCP-Augmented Ingestion

---

## 1. Vision

A board-grade executive cybersecurity dashboard that does what most security
dashboards don't — **speak the language of the board**. The Cockpit unifies
twelve KPI domains across the NIST CSF 2.0 functions, layers an AI narrative
engine on top, and exports a quarterly board packet at the click of a button.

The Cockpit is **source-system agnostic by design**. Whether a user runs
Qualys or Tenable, CrowdStrike or SentinelOne, OneTrust or Prevalent — the
Cockpit ingests their data through an AI translation layer that maps any
source to a canonical KPI schema. No vendor-specific code is required to
get started.

This project is intentionally a portfolio artifact. It is engineered to be
opened, run, and reviewed in under sixty seconds by an executive recruiter or
hiring CISO.

---

## 2. Positioning Statement

> *"I don't just run security — I report it the way the board needs to consume it."*

Most dashboards stop at charts. The Cockpit pairs metrics with executive-grade
commentary, target-vs-actual context, and a printable board packet — turning
operational data into governance signal.

---

## 3. Executive Qualities the Codebase Demonstrates

| Quality | How the project proves it |
| --- | --- |
| **Architectural thinking** | Cleanly separated UI, API, services, models, and ingest layers |
| **Data discipline** | Pydantic schemas, validated KPI contracts, documented data dictionary |
| **Communication-first design** | AI narrative engine + Board View + auto-generated PDF |
| **Operational maturity** | Docker, pytest, pre-commit hooks, reproducible builds |
| **AI fluency** | Claude integrated as a first-class architectural component, governed end-to-end |
| **AI governance** | Provenance, confidence scoring, human-review queue, redaction — built in, not bolted on |

---

## 4. Architecture — The AI-First Ingest Model

The Cockpit is built for the **post-adapter era**. Rather than maintaining
vendor-specific connectors, the Cockpit uses an AI translation layer that
maps any source to a canonical KPI schema.

```
┌──────────────────────────────────────────────────┐
│  THE COCKPIT (UI, charts, narrative, PDF)        │  ← knows nothing about Qualys, Tenable, etc.
└────────────────────┬─────────────────────────────┘
                     │  reads ONLY from CanonicalKPI rows
┌────────────────────┴─────────────────────────────┐
│  CANONICAL KPI STORE (SQLite / DuckDB)           │  ← deterministic, auditable, board-ready
└────────────────────┬─────────────────────────────┘
                     │  populated at ingest time
┌────────────────────┴─────────────────────────────┐
│  AI TRANSLATOR (Claude)                          │
│   - reads source data                            │
│   - reads canonical schema + data dictionary     │
│   - emits CanonicalKPI rows + provenance         │
│   - tags every row with confidence + source      │
└────────────────────┬─────────────────────────────┘
                     │
        ┌────────────┼────────────┬───────────────┐
        │            │            │               │
   ┌────┴────┐  ┌────┴────┐  ┌────┴────┐  ┌──────┴──────┐
   │ CSV/    │  │ JSON    │  │ PDF     │  │ Vendor API  │
   │ Excel   │  │ Export  │  │ Report  │  │ Connection  │
   └─────────┘  └─────────┘  └─────────┘  └─────────────┘
```

### Three architectural commitments

1. **Translate at ingest, never at render.** The AI runs once when a source
   is loaded. Everything downstream — charts, narrative, PDF — is
   deterministic Python reading canonical rows. A board packet generated on
   Monday is identical to the one generated on Friday.

2. **Govern every translation.** Each canonical row carries provenance:
   `source_system`, `source_record_id`, `translation_model`,
   `translation_prompt_version`, `translation_confidence`,
   `human_reviewed_bool`. Audit trail is non-negotiable.

3. **Hybrid roadmap.** Once a translation pattern is proven, the Cockpit can
   ask Claude to emit a permanent Python adapter for that source —
   future ingests skip the model entirely. MCP integration becomes an
   optional analyst overlay in v2 (off by default for board views).

This pattern is named in the README as **AI-First, Adapter-Optimized,
MCP-Augmented Ingestion**.

---

## 5. Scope — The Twelve KPI Domains

Aligned to NIST CSF 2.0 functions: **Govern, Identify, Protect, Detect,
Respond, Recover.**

| # | Domain | Sample KPIs | CSF Function |
| --- | --- | --- | --- |
| 1 | Asset & Inventory | Asset coverage %, shadow IT count | Identify |
| 2 | Risk Posture | Composite Risk Index, top-5 risks aging | Identify |
| 3 | Governance & Policy | Policy freshness, exception backlog | Govern |
| 4 | Identity & Access | MFA %, privileged hygiene, orphaned accounts | Protect |
| 5 | Vulnerability Management | KEV exposure, P1 SLA %, MTTR | Protect |
| 6 | Endpoint Security | EDR coverage, agent health %, isolations | Protect |
| 7 | Data Protection | DLP events, encryption %, DSAR turnaround | Protect |
| 8 | Threat Detection | MTTD, alert volume, false-positive rate | Detect |
| 9 | Incident Response | MTTR, sev-1 count, post-incident actions | Respond |
| 10 | Recovery & Resilience | RTO/RPO attainment, BCP test pass rate | Recover |
| 11 | Third-Party Risk | Vendor tier mix, attestation freshness, residual | Govern |
| 12 | Human Risk & Awareness | Phish-click %, report %, training % | Protect |

Each canonical KPI row carries a uniform contract:

```
domain | metric_name | value | target | prior_period_value |
unit | rag_status | business_unit | as_of_date |
source_system | source_record_id | translation_model |
translation_prompt_version | translation_confidence |
human_reviewed_bool | source_excerpt
```

That schema is the single most important design decision in the project. It
is also the contract the AI translator is bound to honor.

---

## 6. Technical Stack

| Layer | Tool | Purpose |
| --- | --- | --- |
| Dashboard UI | Plotly Dash | Python-native, board-quality visuals |
| API layer | FastAPI | Clean separation of data and presentation |
| Storage | SQLite → DuckDB | Zero-setup, recruiter clones and runs immediately |
| Data validation | Pydantic v2 | Enforces clean KPI contract — AI output gate |
| Synthetic data | Faker + NumPy | Realistic 24-month seasonality |
| AI ingest | Anthropic Python SDK | Source-agnostic translation engine |
| AI narrative | Anthropic Python SDK | Executive commentary engine |
| PDF export | WeasyPrint | Board-ready packet generation |
| Packaging | uv + Docker | Reproducible, modern tooling |
| Testing | pytest | Quality discipline |

---

## 7. Repository Structure

```
ciso-cockpit/
├── README.md                        # Portfolio centerpiece
├── PROJECT_PLAN.md                  # This document
├── LIMITATIONS.md                   # Honest scope of AI translator
├── pyproject.toml
├── docker-compose.yml
├── Dockerfile
├── .env.example
├── data/
│   ├── seed_generator.py            # 24-month synthetic history
│   ├── samples/                     # Sample Qualys/Tenable/Tanium files
│   └── ciso_cockpit.db
├── app/
│   ├── main.py                      # Dash entrypoint
│   ├── api/                         # FastAPI routes
│   ├── models/
│   │   └── canonical.py             # Pydantic CanonicalKPI contract
│   ├── ingest/
│   │   ├── translator.py            # Claude-powered translation engine
│   │   ├── prompts.py               # Versioned translation prompts
│   │   ├── validator.py             # Pydantic + business rule gate
│   │   ├── cache.py                 # Hash-keyed translation cache
│   │   └── review_queue.py          # Human-in-the-loop spot checks
│   ├── db/                          # SQLAlchemy models
│   ├── services/
│   │   ├── kpi_service.py
│   │   ├── narrative_service.py     # Claude commentary integration
│   │   └── pdf_service.py
│   ├── components/
│   │   ├── kpi_card.py
│   │   ├── heatmap.py
│   │   ├── trend.py
│   │   └── rag_badge.py
│   └── pages/
│       ├── overview.py
│       ├── identify.py
│       ├── protect.py
│       ├── detect.py
│       ├── respond.py
│       ├── recover.py
│       ├── govern.py
│       └── board_view.py            # Print-optimized export mode
├── tests/
├── docs/
│   ├── methodology.md               # Scoring algorithm whitepaper
│   ├── data_dictionary.md           # Executable contract for the AI translator
│   ├── governance.md                # AI ingest governance model
│   └── screenshots/
└── notebooks/
```

---

## 8. Sprint Plan

### Sprint 0 — Foundation *(4–6 hours)*

- [ ] Initialize repository, VS Code workspace, `pyproject.toml` with `uv`
- [ ] Configure pre-commit hooks: ruff, black, mypy
- [ ] Define `CanonicalKPI` Pydantic v2 schema with full provenance fields
- [ ] Author `data_dictionary.md` (becomes the AI's translation contract)
- [ ] Build `seed_generator.py` producing 24 months of canonical synthetic data
- [ ] Populate SQLite, confirm "hello cockpit" Dash app boots
- [ ] First commit: PROJECT_PLAN.md, README skeleton, LIMITATIONS.md

**Exit criteria:** `uv run python -m app.main` opens a working shell at
`localhost:8050` populated with synthetic canonical rows.

---

### Sprint 1 — Core Dashboard *(6–8 hours)*

- [ ] Overview page: twelve KPI cards with sparklines, RAG borders, prior-period delta
- [ ] NIST CSF function tabs across the top
- [ ] Risk heatmap (likelihood × impact) with click-through to risk register
- [ ] Trend chart with target-band overlay (reusable pattern)
- [ ] Page layout: header, sub-nav, footer with last-refresh timestamp

**Exit criteria:** A reviewer lands on the overview page and immediately
understands enterprise security posture without scrolling.

---

### Sprint 2 — AI Ingest Layer *(8–10 hours)*

- [ ] `translator.py` — accepts CSV / JSON / PDF / pasted text, returns canonical rows
- [ ] `prompts.py` — versioned translation prompts referencing the schema and dictionary
- [ ] `validator.py` — Pydantic + business-rule validation gate; reject with reasons
- [ ] `cache.py` — hash-keyed cache so re-ingests are free and deterministic
- [ ] `review_queue.py` — surface 5% of translations for human spot-check
- [ ] Sample files in `data/samples/`: Qualys CSV, Tenable JSON, Tanium export, hand-built CSV
- [ ] Ingest UI: drag-drop or paste, see translation result with confidence and provenance
- [ ] `governance.md` — full write-up of the governance model

**Exit criteria:** A user drops a Qualys CSV *and* a Tenable JSON into the
Cockpit on the same day and sees both populate the vulnerability management
tile correctly.

---

### Sprint 3 — Drill-Downs and Interactivity *(6–8 hours)*

- [ ] Per-function pages with detailed KPI views and supporting context
- [ ] Filters: timeframe (3/6/12/24 months), business unit, severity
- [ ] Target-vs-actual chart pattern formalized as reusable component
- [ ] CSV export per chart
- [ ] Cross-page filter state persistence

**Exit criteria:** Every KPI tile drills to a meaningful detail view.

---

### Sprint 4 — Board View and AI Narrative *(8 hours — the differentiator)*

- [ ] **Board Mode** toggle: removes nav chrome, single-page layout, print-optimized CSS
- [ ] `narrative_service.py`: KPI delta payload → Claude → 3-paragraph executive summary
- [ ] Quarterly delta commentary auto-generated per domain
- [ ] System prompt enforces executive voice: direct, no fluff, board-tone
- [ ] Cache narratives keyed on data hash (avoid regenerating per page load)
- [ ] WeasyPrint PDF export: cover page → exec summary → top 5 risks → recommendations

**Exit criteria:** A generated PDF could plausibly be presented to an Audit
Committee without further editing.

---

### Sprint 5 — Polish and Portfolio Lift *(4–6 hours)*

- [ ] Dockerize: `docker-compose up` runs the full stack
- [ ] README final pass with: pitch, GIF, screenshots, architecture diagram
- [ ] `methodology.md` whitepaper documenting the scoring algorithm
- [ ] Demo GIF (ScreenToGif or Kap)
- [ ] Optional: deploy to Render or Fly.io free tier for live link
- [ ] LinkedIn launch post drafted

**Exit criteria:** A recruiter can clone, run, and present the project from a
single README in under sixty seconds.

---

## 9. AI Leverage Map

| Use case | What Claude does |
| --- | --- |
| **Source translation** | Maps any vendor format → CanonicalKPI rows |
| Narrative service | Converts KPI deltas into executive commentary |
| Risk story synthesizer | Frames the top-5 risks as a portfolio narrative |
| Recommendation generator | Suggests investment priorities tied to risk reduction |
| PDF cover memo | Drafts a quarterly "from the CISO" opening letter |
| README and docs | Co-authors documentation in your executive voice |

---

## 10. AI Governance Model (summary — full version in `docs/governance.md`)

| Concern | Control |
| --- | --- |
| Hallucinated values | Pydantic validation + range checks + reject rows missing provenance |
| Non-determinism | `temperature=0`; cache by input hash; store verbatim model output |
| Schema drift | Versioned translation prompts; mismatch logging |
| Cost | Translate once at ingest, never at render; aggressive caching |
| Auditability | Every row carries source, model, prompt version, confidence, review state |
| Sensitive data | Optional local-mode small model; configurable redaction (IPs, hostnames, IDs) |
| Wrong mapping | 5% spot-check sampling routes translations to a human-review queue |

---

## 11. Definition of Done

The project is complete when **all six** of the following are true:

1. `git clone` followed by `docker-compose up` produces a running dashboard
   with no manual configuration.
2. A user can drop a CSV, JSON, or PDF from any vendor and see canonical
   KPI rows populated within seconds.
3. The Board View exports a polished PDF that reads like a real CISO packet.
4. The README opens with a pitch, a GIF, and a one-command quick start.
5. The codebase passes ruff, black, mypy, and pytest with no warnings.
6. The project tells the executive story without a human narrator present.

---

## 12. Out of Scope (for v1)

- Live MCP analyst-mode overlay
- Auto-generation of permanent Python adapters (Phase 2 optimization)
- Multi-tenant architecture
- Authentication / RBAC
- Alerting / incident workflow

These are deliberate omissions. The Cockpit is a **board communication tool**,
not an operational SOC console. Scope discipline is itself part of the
executive signal.

---

## 13. Roadmap Beyond v1

- **Phase 2: AI-generated adapters.** When a translation pattern stabilizes,
  Claude emits a permanent Python adapter for that source. Future ingests
  skip the model entirely. Best of both worlds — long-tail flexibility plus
  hot-path determinism.
- **Phase 2: MCP analyst overlay.** Optional, off by default. Enables
  ad-hoc queries like "what changed in Tenable since last Tuesday." Never
  feeds the board view.
- **Compliance posture overlay** (SOC 2, ISO 27001, PCI DSS)
- **Risk register** with full ownership and remediation tracking
- **Confluence and SharePoint** embeddable widgets
- **Weekly KRI digest** delivered via Slack

---

*Document maintained alongside the codebase. Updates accompany each sprint
close-out.*
