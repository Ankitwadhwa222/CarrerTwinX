# CareerTwinX — 5-Minute Evaluation Pitch

- **Live app:** https://careertwinx-web.onrender.com/
- **API status:** https://careertwinx-api.onrender.com/api/health
- **Source code:** https://github.com/Ankitwadhwa222/CarrerTwinX

## Five-minute pitch and demo

### 0:00–0:35 | The problem

**Say:** “Early-career candidates often know what role they want, but not which skills to build next. CareerTwinX turns a candidate profile into visible role gaps and a practical learning plan.”

**Then open:** **Twin** — introduce the profile overview.

### 0:35–1:15 | Build a candidate profile

**Say:** “Candidates can start with a sample profile or import resume text or a PDF. The parser suggests skills, and the candidate can review and edit them; it does not claim to verify ability.”

**Then open:** **Resume** — demonstrate with a sanitized sample, then show **Profile Draft**. Avoid uploading a real personal resume during a public evaluation.

### 1:15–2:00 | Understand role gaps

**Say:** “The app compares listed skills with the selected role’s configured requirements. It shows what is present and what is missing, rather than inventing a hiring score.”

**Then open:** **Role Gaps**, followed by **Skills** to show the skill graph and prerequisites.

### 2:00–2:50 | Make a feasible plan

**Say:** “The roadmap orders missing skills around prerequisites and the candidate’s available study hours. Progress is recorded as self-reported, not independently verified, and can be reviewed or deleted.”

**Then open:** **Roadmap** — show the time budget, planned skills, and progress history.

### 2:50–3:15 | Find learning resources

**Say:** “CareerTwinX connects skills to a searchable catalog of 41 learning links, so a gap can lead to a next step.”

**Then open:** **Resources** — search or filter the catalog.

### 3:15–3:55 | Connect skills to project evidence

**Say:** “Portfolio Proof Map compares skills in the candidate profile with signals in their public GitHub repositories. Each match links back to a project. These metadata signals help organize a portfolio; they do not prove skill proficiency.”

**Then open:** **Proof Map** — enter a public GitHub username and inspect a repository-level signal. GitHub’s free unauthenticated API requires no token; the app reads metadata only, does not clone or save repositories, and is subject to GitHub rate limits.

### 3:55–4:30 | Explain the engineering

**Say:** “The frontend uses React and Vite. The API uses FastAPI, SQLAlchemy, Alembic, and PostgreSQL. Profile saves are account-scoped; authentication uses secure cookies and CSRF checks. The backend test suite and production frontend build pass.”

**Then open:** the API status link above or the GitHub repository.

### 4:30–5:00 | Close honestly

**Say:** “CareerTwinX focuses on transparent planning, not unsupported placement or salary predictions. Its current requirements and effort estimates are curated starting points; they need validation against trusted data and user feedback.”

**Then open:** **Future enhancements** below.

## Future enhancements

- Enable and monitor scheduled Jobicy ingestion; configure the optional Adzuna India job-search provider.
- Enable optional, consent-based AI resume skill suggestions after configuring a provider and evaluating its results.
- Validate role requirements, prerequisites, effort estimates, and learning links against traceable sources.
- Complete end-to-end Google and GitHub sign-in testing; add monitoring, backups, and restore checks.

## Demo notes

- **Jobs & Roles** refreshes results on entry and filter changes. Browser location permission can preselect a nearby city when the detected country is India; if unavailable, use the location autocomplete, which sends the typed place query to Geoapify with an India-only country filter. Approximate coordinates rounded to about 1 km are sent to OpenStreetMap Nominatim for reverse geocoding. Configure backend `GEOAPIFY_API_KEY` for place suggestions. Jobicy is an APAC source with no radius-search support, so only listings that explicitly identify India are displayed and ambiguous/global locations are excluded. Adzuna searches India via its India endpoint; radius results require `ADZUNA_APP_ID` and `ADZUNA_APP_KEY`. The salary threshold applies to Adzuna only.
- LinkedIn and Naukri are outbound search shortcuts, not imported listings or API integrations. Job results link to the original provider; the application tracker is account-scoped. Signed-in users can download their profile revisions, progress evidence, job applications, and private notes as JSON.
- The signed-in application tracker shows personal status counts, a response rate based on submitted applications, and follow-up suggestions for applications left in Applied for at least 14 days. These are calculated from user-managed tracker data, not market benchmarks.
- **Proof Map** compares current profile skills with language, topic, repository-name, and description signals in up to 100 recently pushed public GitHub repositories. It uses GitHub’s free unauthenticated public API (no API key), reads metadata only, and links signals to their repositories. It does not inspect source code or verify proficiency; missing metadata matches do not mean a candidate lacks a skill. GitHub rate limits apply.
- Jobicy scheduled runs stay disabled until configured with a database secret and enable flag; manual runs require explicit confirmation.
- The local workspace includes the expanded job-discovery hub, account-scoped application tracker and insights, JSON account-data export, self-service account deletion, and **Proof Map**. These changes are not in the hosted demo until deployed.
- AI skill extraction is currently disabled until a provider key and model are configured.
- Google and GitHub callback-to-session flows are tested locally with mocked provider responses; live sign-in with the real providers is not verified. Demonstrate email/password login unless you have personally verified it.
- Placement and salary predictions were intentionally removed because the project has no validated career-outcome dataset.
