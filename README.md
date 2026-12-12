# CareerTwinX — 5-Minute Evaluation Pitch

- **Live app:** https://careertwinx-web.onrender.com/
- **API status:** https://careertwinx-api.onrender.com/api/health
- **Source code:** https://github.com/Ankitwadhwa222/CarrerTwinX



- **Jobs & Roles** refreshes results on entry and filter changes. Browser location permission can preselect a nearby city when the detected country is India; if unavailable, use the location autocomplete, which sends the typed place query to Geoapify with an India-only country filter. Approximate coordinates rounded to about 1 km are sent to OpenStreetMap Nominatim for reverse geocoding. Configure backend `GEOAPIFY_API_KEY` for place suggestions. Jobicy is an APAC source with no radius-search support, so only listings that explicitly identify India are displayed and ambiguous/global locations are excluded. Adzuna searches India via its India endpoint; radius results require `ADZUNA_APP_ID` and `ADZUNA_APP_KEY`. The salary threshold applies to Adzuna only.
- LinkedIn and Naukri are outbound search shortcuts, not imported listings or API integrations. Job results link to the original provider; the application tracker is account-scoped. Signed-in users can download their profile revisions, progress evidence, job applications, and private notes as JSON.
- The signed-in application tracker shows personal status counts, a response rate based on submitted applications, and follow-up suggestions for applications left in Applied for at least 14 days. These are calculated from user-managed tracker data, not market benchmarks.
- **Proof Map** compares current profile skills with language, topic, repository-name, and description signals in up to 100 recently pushed public GitHub repositories. It uses GitHub’s free unauthenticated public API (no API key), reads metadata only, and links signals to their repositories. It does not inspect source code or verify proficiency; missing metadata matches do not mean a candidate lacks a skill. GitHub rate limits apply.
- Jobicy scheduled runs stay disabled until configured with a database secret and enable flag; manual runs require explicit confirmation.
- The local workspace includes the expanded job-discovery hub, account-scoped application tracker and insights, JSON account-data export, self-service account deletion, and **Proof Map**. These changes are not in the hosted demo until deployed.
- AI skill extraction is currently disabled until a provider key and model are configured.
- Google and GitHub callback-to-session flows are tested locally with mocked provider responses; live sign-in with the real providers is not verified. Demonstrate email/password login unless you have personally verified it.
- Placement and salary predictions were intentionally removed because the project has no validated career-outcome dataset.
