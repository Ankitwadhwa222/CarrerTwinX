# CareerTwinX Production Delivery Plan

## Product direction

CareerTwinX helps an early-career candidate choose a target role, understand skill gaps using evidence from their resume and current job descriptions, and follow a feasible learning plan that adapts as they verify progress.

The product must distinguish observed evidence from estimates. It must not present placement probabilities, salary predictions, SHAP values, causal effects, or Bayesian updates as factual unless the underlying data and method support those claims.

## Final architecture (use this from the first phase)

- **Frontend:** React + Vite; configure API URLs per environment.
- **API:** FastAPI with typed request/response schemas.
- **Primary database:** managed PostgreSQL, accessed through SQLAlchemy and versioned with Alembic migrations.
- **Search and retrieval:** PostgreSQL full-text search initially; add pgvector in the same database when semantic retrieval is useful.
- **AI:** pretrained LLM and embedding models behind a provider interface. Use structured extraction, retrieval-grounded answers, source citations, evaluation cases, and cost/time limits. Custom model training is not a launch dependency.
- **Career constraints:** keep authorization, profile validation, prerequisite checks, and study-hour budgets deterministic and testable.
- **Async work:** add a Redis-backed worker only when scheduled ingestion or longer document processing requires it.
- **Resume files:** avoid retaining originals unless needed; if retained, use private object storage with explicit retention and deletion.

Avoid premature microservices, Kubernetes, a separate vector database, and training a placement model on synthetic labels.

## Phases

### Phase 1 — Production foundation (complete)

**Goal:** make the existing application configurable and safe to evolve without changing its core stack.

- Use environment-specific frontend API configuration and a local Vite `/api` proxy.
- Restrict backend CORS to configured origins; set production origins explicitly.
- Replace direct database access patterns with SQLAlchemy and Alembic migrations.
- Define normalized, versionable records for users, candidate profiles, skills, roles, and progress.
- Harden authentication, OAuth callback configuration, secrets, request validation, and upload limits.
- Add focused backend and API tests that do not depend on a developer's personal database.
- Correct documentation that currently describes PostgreSQL-backed behavior as SQLite.

**Acceptance:** a fresh developer setup and a production-like deployment use the same schema and code paths; configuration is external; migrations can create/update the database; tests can run against an isolated test database.

**Progress:** frontend API origin uses `VITE_API_BASE_URL`, local Vite proxies `/api`, and backend CORS/cookie settings are environment-configurable. SQLAlchemy models and Alembic migrations define users, skills, roles, versioned candidate profiles, profile-skill snapshots, and progress events; the baseline migration preserves existing rows, while a follow-up migration adds the profile/progress schema. Authentication rejects weak fallback secrets, verifies OAuth state and provider identities, stores JWT sessions only in HttpOnly cookies, uses CSRF tokens and allowed-origin checks on authenticated writes, and no longer sends bearer credentials through browser storage or OAuth URLs. Google and GitHub callback-to-session tests now exercise mocked provider token/profile responses; live sign-in with real provider credentials remains an operator verification step. UI and docs label synthetic outputs, seeded market data, heuristic roadmaps, sensitivity comparisons, and session-only milestone checks. Request validation caps profile skill lists and resume inputs; PDFs are limited to 5 MB/50 pages and extracted text to 50,000 characters. Auth, API, settings, and migration tests run against isolated SQLite databases, including fresh and pre-existing schemas. The local PostgreSQL database `careertwin_db` is migrated to head and is now the configured runtime database. Legacy catalog records were already present in PostgreSQL; five non-conflicting legacy users were imported. Four duplicate-email rows were left untouched in PostgreSQL to avoid overwriting account data, and the legacy SQLite file remains as a backup.

### Phase 2 — Trusted data ingestion (in progress)

**Goal:** ground recommendations in traceable, current data.

- Choose permitted job-posting and learning-resource sources; record source, retrieval time, region, and license/usage constraints.
- Normalize job postings, roles, skills, and resource metadata into PostgreSQL.
- Add repeatable ingestion, deduplication, freshness checks, and failure visibility.
- Build search over the ingested corpus; add pgvector only if keyword/full-text retrieval is insufficient.
- Remove or clearly label seeded market numbers and generated salary curves until real data replaces them.

**Acceptance:** every displayed market fact has provenance and a date; stale or failed ingestion is visible rather than reported as live data.

**Progress:** Jobicy is the first source, using its public APAC engineering feed. The provider does not offer an India geography filter, so this is not represented as India-specific or comprehensive market coverage. Revision `0003_job_postings_ingestion` adds normalized posting and ingestion-run tables with provider, direct source URL, query region, publication/retrieval timestamps, status checks, and ingestion outcomes. A manual, idempotent importer rate-limits syncs to at most hourly, pages within a bounded maximum, checks statuses in batches, and persists failures. The API and Jobs & Roles view expose active listings with Jobicy attribution, original links, and a 24-hour freshness state. No compensation facts are derived from these listings. Revision `0004_learning_resource_catalog` normalizes the existing per-skill resource links and their associations, backfilling metadata already stored in the skill seed records. `GET /api/learning-resources` supports bounded text, skill, and type filters, and the frontend includes a discovery view. It stores URLs and catalog metadata only; it does not fetch source pages or claim independent review of licensing, availability, or instructional quality.

**Progress:** an opt-in GitHub Actions workflow can run the bounded importer every six hours, gated by the `CAREERTWIN_JOBICY_INGESTION_ENABLED` repository variable and `CAREERTWIN_DATABASE_URL` secret. Manual runs require explicit confirmation. The workflow verifies that ingestion migrations are present and never applies migrations itself.

**Progress:** revision `0005_job_applications` adds an account-scoped saved-job and application tracker. Users can add jobs manually or save supported feed listings, update their status and private notes, and remove entries. API writes require the existing session, origin, and CSRF protections; duplicate source listings are rejected. LinkedIn and Naukri connectors are not included because they require authorized API access or a partnership.

**Progress:** signed-in users can download a JSON export of their account profile, saved profile revisions and skills, complete progress history, and job applications. The export excludes password hashes and authentication tokens and is returned with `Cache-Control: no-store`.

**Progress:** signed-in users can permanently delete their account after typing an explicit confirmation. The operation removes the user's profile revisions and skills, progress events, tracked jobs, and account record in one transaction, then clears the session cookies; the frontend also clears the deleted profile from its current state.

**Progress:** the signed-in tracker now calculates personal stage counts, an application response rate, interview/offer totals, and follow-up suggestions for applications still marked Applied after 14 days. These insights use only user-managed tracker data and do not claim market benchmarks or predict hiring outcomes.

**Progress:** Portfolio Proof compares a candidate's declared profile skills with language, topic, repository-name, and description signals from up to 100 recently pushed public GitHub repositories. It uses GitHub's free unauthenticated public API without cloning source code, storing repository data, or asserting skill verification; users can inspect each source-linked signal and missing metadata matches.

**Progress:** Jobs & Roles now includes a filtered discovery hub. It combines source-attributed Jobicy listings with optional live Adzuna India results and supports role, Indian location, distance, recency, employment type, and minimum-salary filters; results load on page entry and refresh automatically on selection changes. Browser permission can preselect a nearby city only when OpenStreetMap reverse geocoding confirms India; approximate coordinates are rounded to about 1 km. A Geoapify autocomplete endpoint provides India-only city, district, and state suggestions when users search manually; typed place queries are sent to Geoapify and require backend `GEOAPIFY_API_KEY`. Jobicy is an APAC feed, so only listings explicitly identifying India are displayed and ambiguous/global listings are excluded; it does not support radius filtering. The salary threshold is Adzuna-only because Jobicy salary currencies and pay periods vary. Adzuna requires backend `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` credentials; search terms and locations are sent to that provider, and its result listings are not persisted. LinkedIn and Naukri remain outbound search shortcuts, not imported listings or API integrations.

**Remaining:** configure the database secret and enable flag only after applying all required migrations to the intended PostgreSQL database; the workflow has not been enabled or run from this workspace. Validate the existing learning links and their use terms, and select any additional learning-resource source only after its permissions and update policy are reviewed; the current resource library is a search interface over seeded links, not a live external corpus. Validate live Adzuna availability and retain clear source-specific coverage limits; replace seeded market statistics only when defensible data supports those measures.

### Phase 3 — Evidence-backed AI workflow

**Goal:** use AI for useful language and matching tasks, not fabricated certainty.

- Extract resume fields and skills into a validated schema; return evidence snippets and confidence/uncertainty for user review.
- Retrieve relevant role requirements and learning resources from the trusted corpus.
- Explain skill gaps with citations to the resume and retrieved sources.
- Add provider abstraction, prompt/version tracking, evaluation cases, timeouts, privacy controls, and usage limits.
- Keep user confirmation in control of profile changes; do not silently infer sensitive or missing facts.

**Acceptance:** recommendations can be traced to source material; extraction errors and uncertain fields are correctable; AI failure is surfaced cleanly.

**Progress:** the first opt-in AI slice is implemented for pasted resume text. An environment-configured OpenAI-compatible pretrained model proposes only skill IDs from the current graph and must attach short evidence quotes. The backend verifies the IDs and quote text, returns suggestions for review, and never applies or stores them automatically. Use requires authentication, CSRF/origin checks, explicit per-request consent, a 20-second provider timeout, bounded output, and a process-local per-user request limit. No provider credentials are committed; the feature remains disabled until configured. This slice does not yet extract full profile fields, retrieve job/resource context, or generate grounded career recommendations.

**Progress:** an operator-run smoke evaluator (`python -m app.core.ai_resume_evaluation` from `backend`) now checks the configured model against synthetic, non-personal examples covering explicit skills, learning interests, negation, and prompt injection. It reports aggregate precision/recall/F1 and failed cases without persisting or printing resume text; it is a diagnostic, not evidence of production accuracy.

**Remaining:** run the smoke evaluator after configuring a provider, then evaluate extraction quality on consented/redacted examples; add persisted prompt/version metrics without resume text and a distributed usage limit before multi-worker deployment; retrieve source-attributed role/resource evidence for explanations and recommendations; expand beyond skill extraction only with evidence and user confirmation.

### Phase 4 — Persistent digital twin and roadmaps

**Goal:** create a useful evolving candidate profile and feasible plans.

- Persist profile revisions and milestone events with timestamps and evidence; do not keep progress only in browser state.
- Generate role-specific gaps and schedules that respect prerequisite edges, available hours, and user priorities.
- Rank candidate learning actions using explicit, explainable signals from role requirements and source data.
- Remove fixed DSA/capstone increments and unsupported probability uplift claims.
- Treat progress as user-verified evidence; update plans when the profile or target role changes.

**Acceptance:** saved progress survives sessions; each roadmap fits the time budget and prerequisite rules; plan changes are explainable.

**Progress:** authenticated profile saves now create normalized, versioned snapshots and skill associations while maintaining the existing `users.twin_state` session-restore contract. Duplicate saves reuse the latest identical revision, unknown skill IDs are rejected, and the UI confirms the saved revision. Signed-in roadmap checkmarks append timestamped, account-scoped `user_reported` and `withdrawn` events with self-report source metadata and an optional 500-character evidence field; events link to the latest saved profile revision when available, and the UI restores their latest state across sessions. These events are explicitly not verified completion evidence. The configured PostgreSQL database was not migrated.

**Progress:** signed-in users can view timestamped progress history, optional evidence text, and linked profile revision IDs in the Roadmap view. Individual events and the complete account history can be deleted through CSRF/origin-protected account-scoped APIs.

**Progress:** roadmap completion no longer applies preset profile changes or reports simulated score gains. The public scenario-update endpoint was removed. Plans now use role skill requirements, prerequisite edges, the hour budget, saved profile skills, and user-reported completed skill IDs; response and UI show skill coverage and planned effort instead of synthetic model scores.

**Remaining:** define a retention policy beyond user-initiated deletion; improve the seeded role/skill requirements and effort estimates with traceable, validated sources; verify plan usability with real users. The current schedule is a heuristic ordering, not a globally optimized calendar.

### Phase 5 — Measured prediction and production operations

**Goal:** add predictive claims only when valid labels exist, and operate the service reliably.

- Train a custom model only if representative, consented career outcome data and a defensible target are available.
- Establish leakage-resistant evaluation, calibration, subgroup checks, uncertainty reporting, model versioning, and monitoring before exposing predictions.
- Until then, show descriptive skill coverage and evidence-based fit—not a fabricated placement probability or salary.
- Add CI, staged deployment, structured logs, error reporting, backups/restore checks, privacy retention/deletion, and service health monitoring.

**Acceptance:** releases are repeatable; failures are observable; any predictive metric has documented data provenance and evaluation results.

**Progress:** a secret-safe GitHub Actions workflow now runs Python compilation and the isolated backend suite, installs locked frontend dependencies with `npm ci`, and verifies the production build. `.gitignore` prevents local environment files, databases, dependencies, build output, coverage data, and editor metadata from being added to source control. The workflow does not receive or print provider credentials and does not migrate a real database.

**Progress:** removed the synthetic placement/salary model, generated training dataset, model-sensitivity endpoint, and seeded market-statistics/salary-curve endpoint from the active product. The API and UI now show profile skill coverage against configured role requirements, curated learning plans, and attributed Jobicy listings. This prevents synthetic labels and fabricated salary curves from being presented as useful predictions.

**Remaining:** deploy to a selected host, provision and explicitly migrate a PostgreSQL environment, add structured logs/monitoring and backup/restore checks, and validate role requirements/effort estimates with traceable sources and users. The optional AI extraction adapter still requires an operator-configured provider and quality evaluation before production use.

## Current prototype facts

- The backend uses a SQLAlchemy engine with the PostgreSQL `psycopg2` driver; the ignored legacy `backend/careertwin.db` file is not used at runtime and is retained as a backup.
- No placement probability, salary prediction, model sensitivity, or generated salary-distribution output is exposed.
- Resume parsing remains keyword/regex-based with guessed defaults. Role requirements, skill prerequisites, and effort estimates are curated seed data rather than a continuously verified corpus.
- Jobicy ingestion is manual and APAC-filtered, not India-specific; job postings are not representative market statistics.

These are known limitations, not production guarantees. Continue collecting provenance and evaluation evidence before adding any predictive claims.
