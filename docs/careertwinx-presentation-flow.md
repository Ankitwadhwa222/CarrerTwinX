# CareerTwinX Presentation Flow

## Five-minute presentation story

```mermaid
flowchart LR
    P["Problem<br/>Candidates lack a clear, practical path from their current skills to a target role"] --> S["CareerTwinX<br/>A transparent career-planning platform"]
    S --> D1["1. Build a profile<br/>Resume or reviewed skills"]
    D1 --> D2["2. Understand role gaps<br/>Skills present vs. curated role requirements"]
    D2 --> D3["3. Plan next steps<br/>Prerequisites, study hours, learning resources"]
    D3 --> D4["4. Portfolio proof map<br/>Compare profile skills with public project metadata"]
    D4 --> D5["5. Discover India jobs<br/>India-only location suggestions and available job feeds"]
    D5 --> D6["6. Track applications<br/>Save a listing and update its status"]
    D6 --> A["Architecture and responsible limits<br/>React + FastAPI + PostgreSQL<br/>No unsupported hiring or salary predictions"]
```

## Product and data flow

```mermaid
flowchart TD
    C["Candidate"] --> UI["React + Vite web app"]
    UI --> AUTH{"Sign in or create account"}
    AUTH --> API["FastAPI API"]

    API --> PROFILE["Create or update candidate profile"]
    PROFILE --> RESUME{"Add resume or enter skills"}
    RESUME --> PARSE["Parse resume text/PDF"]
    PARSE --> REVIEW["Candidate reviews and edits suggested skills"]
    RESUME --> MANUAL["Enter or edit skills manually"]
    MANUAL --> SAVE_PROFILE["Save account-scoped profile"]
    REVIEW --> SAVE_PROFILE
    SAVE_PROFILE --> DB[("PostgreSQL")]

    SAVE_PROFILE --> ROLE["Choose a target role"]
    ROLE --> GAP["Compare profile skills with curated role requirements"]
    GAP --> MATCH["Show skills present and skills to build"]
    MATCH --> PLAN["Build a prerequisite-aware learning plan"]
    PLAN --> RESOURCES["Browse linked learning resources"]
    PLAN --> PROGRESS["Record self-reported progress"]
    PROGRESS --> DB

    UI --> PORTFOLIO["Enter a public GitHub username"]
    PORTFOLIO --> GH_API_ROUTE["FastAPI requests public repository metadata"]
    GH_API_ROUTE --> GITHUB["GitHub REST API<br/>Free; no token; public repositories only"]
    GITHUB --> GH_DATA["Return up to 100 recently pushed repositories"]
    PROFILE --> EVIDENCE_MAP["Match profile skills with repository language, topics, name, and description"]
    GH_DATA --> EVIDENCE_MAP
    EVIDENCE_MAP --> PROOF["Show source-linked signals and gaps<br/>Evidence is not verified proficiency"]

    UI --> LOC{"Use device location?"}
    LOC -->|"Allow; country is India"| OSM["OpenStreetMap reverse-geocodes rounded coordinates"]
    LOC -->|"Denied, unavailable, or manual search"| GEO["Geoapify suggestions filtered to India"]
    OSM --> CITY["Select an Indian city/location"]
    GEO --> CITY
    CITY --> JOB_API["Search FastAPI job endpoint"]
    JOB_API --> ADZUNA{"Adzuna credentials configured?"}
    ADZUNA -->|"Yes"| ADZUNA_IN["Search Adzuna India by city and radius"]
    ADZUNA -->|"No"| NO_ADZUNA["Show provider setup status"]
    JOB_API --> JOBICY["Use Jobicy feed only for listings explicitly identifying India"]
    ADZUNA_IN --> RESULTS["Show attributed listings and original apply links"]
    JOBICY --> RESULTS
    NO_ADZUNA --> RESULTS
    RESULTS --> APPLY["Apply on the original provider"]
    RESULTS --> TRACK{"Save to application tracker?"}
    TRACK -->|"Yes"| APP_DB["Store/update account-scoped application"]
    APP_DB --> DB

    PARSE --> AI{"Optional AI extraction configured and user consents?"}
    AI -->|"Yes"| LLM["LLM suggests structured skills"]
    LLM --> REVIEW
    AI -->|"No"| REVIEW
```

## Say this while presenting

- Resume parsing suggests information; the candidate reviews it. Optional AI extraction is not required.
- Role coverage is a comparison with curated requirements, not a hiring probability or verified proficiency score.
- Learning steps use curated resources and self-reported progress.
- **Portfolio Proof** compares profile skills with public GitHub repository metadata using the free unauthenticated API. It reads no source code, does not verify proficiency, scans up to 100 recently pushed repositories, and is subject to GitHub rate limits.
- Geoapify supplies India-filtered place suggestions, not job listings. Adzuna supplies India city/radius jobs when configured; Jobicy is a limited APAC feed and only explicit India listings are shown.
- LinkedIn and Naukri links open their own filtered search pages; their listings are not imported into CareerTwinX.
