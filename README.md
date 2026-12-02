# CareerTwinX — Career Planning & Modeling Prototype

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-green.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-cyan.svg)](https://reactjs.org/)

CareerTwinX is a React and FastAPI prototype for exploring career-profile scenarios, skill prerequisites, and study-roadmap ideas. Its current placement and salary outputs come from models trained on generated synthetic labels, while market figures are seeded or illustrative. They are **not validated forecasts, current labor-market data, or career advice**.

---

### Theme

The navbar includes a sun/moon switch for dark and light modes. The selection is
saved in browser local storage, and the first visit follows the operating-system
color preference. Theme application is global across dashboard panels, modals,
forms, and navigation.

## Prototype Components & Current Behavior

```
+---------------------------------------------------------------------------------------+
|                                    CAREERTWINX                                        |
+---------------------------------------------------------------------------------------+
|  1. Resume Parsing       --> Keyword/regex extraction into an editable profile        |
|  2. Knowledge Graph      --> Seeded skill prerequisites and role profiles              |
|  3. Prototype Models     --> Classifier/regressor trained on generated synthetic labels|
|  4. Model Sensitivity    --> One-input-at-a-time score comparisons; not SHAP or causal |
|  5. Learning Roadmap     --> Prerequisite-aware skill gaps within an hour budget          |
|  6. Progress Reports     --> Optional self-reported progress; never changes profile data  |
|  7. Authentication       --> Email/password and provider-based OAuth flows              |
|  8. Interactive Web App  --> Profile controls, graph, and what-if views (React)         |
+---------------------------------------------------------------------------------------+
```

### 1. Career Knowledge Graph (CKG)
A seeded graph currently contains **36 skills** across Languages, DSA, Backend, Frontend, DevOps, and AI/ML. Its prerequisite data is hand-curated seed content, not an ingested or continuously verified skills corpus.

Authenticated profile saves update the compatibility `users.twin_state` record and create a normalized candidate-profile revision with linked skill IDs. Re-saving an unchanged profile reuses its latest revision; unknown skill IDs are rejected. Signed-in roadmap checkmarks append timestamped `user_reported` or `withdrawn` events, scoped to the account and protected by CSRF/origin checks. Reports may include bounded optional text evidence (maximum 500 characters) and are linked to the latest saved profile revision when available. The Roadmap view lists saved history and supports account-scoped deletion of individual events or confirmed deletion of the complete history. These are self-reports, not independently verified evidence; anonymous checkmarks remain session-only.

### 2. Authentication & OAuth 2.0
Email/password registration (PBKDF2-HMAC-SHA256), signed JWT sessions in HttpOnly cookies, CSRF-protected profile writes, Google/GitHub OAuth code exchange, and PostgreSQL-backed profile saving are implemented. Cookie security and SameSite behavior are configurable; use Secure cookies behind HTTPS in deployment. This prototype is not a production identity system.

### 3. Model Sensitivity & What-If Scenarios
The current explanation view compares model scores after changing one input at a time. These values are not SHAP values, causal effects, or reliable estimates of real-world placement chances.

### 4. Constraint-Aware Learning Plan
Builds a prerequisite-aware sequence from role skill requirements and the seeded skill graph, constrained by the user-provided study-hour budget. Persisted progress reports can mark skills as self-reported complete and remove them from future plans. Effort estimates and role requirements are curated inputs, not measured outcomes or an optimal schedule.

### 5. Progress Reports
Roadmap checkmarks create optional self-reported progress events for signed-in users. They do not mutate profile skills or imply independent verification. Users can withdraw individual reports or delete their history.

### Current limitations
- Placement and salary models train at startup on procedural synthetic data. Reported test metrics describe that generated dataset only, not real candidates.
- Market trend rows, role salary ranges, and the salary curve are seeded or illustrative; no live compensation source is connected. A separate Jobicy APAC engineering feed can populate source-attributed job listings, but those listings are not a representative labor-market sample.
- Jobicy listings are fetched only when the ingestion command is run. The feed filter is APAC, not India-specific; active listings are checked against Jobicy's status endpoint, and the interface reports whether the last successful sync is older than 24 hours.
- Resume parsing uses keyword/regex heuristics and accepts PDFs up to 5 MB/50 pages or pasted text up to 50,000 characters. Feature comparisons are simple model sensitivity checks, not SHAP or causal analysis.
- Roadmap requirements, skill prerequisites, and effort estimates are seeded/curated; completion reports are self-reported, not independently verified.
- Profile saves create migration-managed candidate-profile revisions and linked skill snapshots. Signed-in roadmap reports persist as self-reported events with optional short text evidence; they are not proof of completion and do not support attached evidence files.

### Source-attributed job listings (Phase 2)

The first ingestion adapter uses the [Jobicy public API](https://jobicy.com/jobs-rss-feed), filtered to APAC engineering roles. India is not a supported location filter in this source, so APAC results should not be read as India-specific. The feed is recent and remote-focused, not a complete job market or compensation dataset.

After applying database migrations, run one ingestion manually from `backend`:

```bash
python -m alembic upgrade head
python -m app.ingestion.jobicy
```

By default, the command fetches one page of up to 100 listings. Use `--max-pages N` to fetch more pages (maximum 10), or `--region` and `--industry` to select documented Jobicy filters. The importer enforces at least one hour between provider syncs, checks listing status in batches, and reports failures instead of marking them successful. Closed and unknown listings are excluded from active results. The API and Market view link to each original Jobicy listing and visibly show attribution and data freshness. There is no scheduled worker yet; run the command periodically to refresh the feed. Review the [Jobicy API terms and usage guidance](https://jobicy.com/jobs-rss-feed) before changing this integration.

### Searchable learning-resource catalog

The app also exposes `GET /api/learning-resources` for searching the existing
per-skill resource links. Results can be filtered with `q`, `skill_id`,
`resource_type`, and a bounded `limit`. Migration `0004_learning_resource_catalog`
normalizes those link records and their skill associations and backfills links
already present in `skills.resources_json`. The catalog stores metadata and
HTTPS source URLs only; it does not fetch or retain source-page content. Links
are seeded references whose current availability, licensing, and instructional
quality have not been independently verified. Run `python -m alembic upgrade
head` before opening the Learning Resources tab.

### Optional AI-assisted resume skill extraction

The existing local keyword/regex parser remains available. A separate
AI-assisted skill extraction action is available for pasted text when the
server operator configures `CAREERTWIN_LLM_API_KEY` and
`CAREERTWIN_LLM_MODEL` (and, optionally, `CAREERTWIN_LLM_BASE_URL`). The
adapter uses an OpenAI-compatible chat-completions endpoint over HTTPS; plain
HTTP is accepted only for a provider on loopback. AI use requires an
authenticated session, CSRF validation, explicit consent for the exact pasted
text, and is limited to five requests per user per hour per backend process.

The model may return only skill IDs from the current graph and short evidence
quotes. The backend checks each quote against the submitted text; any
unsupported item fails the extraction. Results are not stored or applied
automatically. The user must review each quote and choose skills before they
are added to the in-memory profile. The provider receives the resume text, so
review the provider's privacy and retention terms and remove sensitive details
before consenting. Without provider configuration, this feature stays disabled;
the existing local parser does not send text to an AI service.

---

## 🚀 Quick Start Guide

### Prerequisites
- Python 3.10+
- Node.js 18+

Before starting the backend, copy `backend/.env.example` to `backend/.env`,
configure PostgreSQL, and set a unique `CAREERTWIN_JWT_SECRET` generated with
the documented command. For social sign-in, configure
`GOOGLE_REDIRECT_URI` / `GITHUB_REDIRECT_URI` to the callback URLs registered
with each OAuth provider. Set `FRONTEND_URL` and `CAREERTWIN_CORS_ORIGINS` for
the deployed frontend origin. Set `CAREERTWIN_COOKIE_SECURE=true` for HTTPS
deployments. Prefer frontend and API hosts under the same site; cross-site
cookies require `CAREERTWIN_COOKIE_SAMESITE=none` and may still be restricted by
browser third-party-cookie policies. Never commit `.env` or generated secrets.

### 1. Run the Backend API
```bash
cd backend
pip install -r requirements.txt
python -m alembic upgrade head
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```
API will be live at: `http://127.0.0.1:8000` (Swagger docs at `/docs`)
Configure PostgreSQL through `DATABASE_URL` (or the `PG*` variables) before running migrations.

### Automated validation

The checked-in GitHub Actions workflow runs Python compilation and the isolated
backend test suite, then installs frontend dependencies with `npm ci` and runs
a production Vite build. The workflow does not receive database credentials,
OAuth secrets, or AI provider keys, and it does not run migrations against a
real PostgreSQL database.

### 2. Run the React Frontend
```bash
cd frontend
npm install
npm run dev
```
Frontend will be live at: `http://localhost:5173`

---

## 📂 Project Structure

```
CareerTwinX/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes.py              # FastAPI REST endpoints
│   │   ├── ingestion/
│   │   │   └── jobicy.py              # Jobicy API adapter and repeatable ingestion
│   │   └── core/
│   │       ├── database.py            # SQLAlchemy engine and connection adapter
│   │       ├── models.py              # SQLAlchemy database schema
│   │       ├── knowledge_graph.py     # Skill DAG & prerequisite engine
│   │       ├── dataset_generator.py   # Multi-modal student dataset generator
│   │       ├── predictive_engine.py   # Gradient Boosting Classifier & Regressor
│   │       ├── explainability_engine.py # Model sensitivity and what-if comparisons
│   │       ├── optimizer.py           # Prerequisite-aware heuristic roadmap
│   │       
│   │       ├── profile_parser.py      # Heuristic PDF/text resume parser
│   │       ├── ai_resume_extractor.py # Opt-in, evidence-checked AI skill extraction
│   │       └── learning_resources.py  # Normalization for searchable source links
│   ├── main.py                        # FastAPI entrypoint
│   ├── alembic/                       # Versioned database migrations
│   ├── test_engine.py                 # Backend unit & integration tests
│   ├── tests/                         # Isolated auth, API, migration, ingestion tests
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Navbar.jsx             # Cyber navigation & archetypes
│   │   │   ├── DigitalTwinHero.jsx    # Prototype scores, salary & skill coverage
│   │   │   ├── SimulationSandbox.jsx  # "What-If" slider playground
│   │   │   ├── ExplainabilityInspector.jsx # Model sensitivity and what-if comparisons
│   │   │   ├── KnowledgeGraphExplorer.jsx  # Visual DAG node explorer
│   │   │   ├── RoadmapOptimizer.jsx   # Skill-gap plan and self-reported progress
│   │   │   └── ResumeIngestionModal.jsx # Resume parser and review-first AI skills
│   │   ├── api.js                     # Backend API client
│   │   ├── App.jsx                    # Root React dashboard
│   │   ├── main.jsx
│   │   └── index.css                  # Glassmorphism dark aesthetic
│   ├── package.json
│   └── vite.config.js
└── research_paper_framework.md        # Research proposal; methods are not all implemented
```

---

## Technology
Built with open-source tools including Scikit-learn, NetworkX, FastAPI, React, Vite, Recharts, and PyPDF. Core features do not require an AI API key; the optional resume skill extraction can call the operator-configured OpenAI-compatible provider after explicit user consent.
