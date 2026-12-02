"""FastAPI route handlers for CareerTwinX's career-planning prototype."""
from typing import Dict, List, Any, Literal, Optional
import hmac
import logging
import secrets
from fastapi import APIRouter, UploadFile, File, HTTPException, Query, Request, Response
from fastapi.responses import RedirectResponse
import urllib.parse
from pydantic import BaseModel, Field
import json
import time
from sqlalchemy.exc import OperationalError, ProgrammingError

from ..core.knowledge_graph import ckg_engine
from ..core.optimizer import RoleRequirementsNotFoundError, path_optimizer
from ..core.profile_parser import (
    MAX_RESUME_PDF_BYTES,
    MAX_RESUME_TEXT_CHARACTERS,
    profile_parser,
)
from ..core.ai_resume_extractor import (
    AIExtractionRateLimiter,
    AIProviderConfigurationError,
    AIProviderError,
    PROMPT_VERSION,
    get_ai_provider,
)
from ..core.auth import (
    JWT_EXPIRY_SECONDS,
    ProfileAccountNotFoundError,
    UnknownProfileSkillsError,
    auth_engine,
    get_db,
)
from ..core.settings import get_cors_origins, get_session_cookie_settings
from ..ingestion.jobicy import JOBICY_DOCS_URL, JOBICY_URL, PROVIDER

router = APIRouter(prefix="/api")
logger = logging.getLogger(__name__)
ai_extraction_rate_limiter = AIExtractionRateLimiter()
OAUTH_STATE_TTL_SECONDS = 600
SESSION_COOKIE_NAME = "careertwin_session"
CSRF_COOKIE_NAME = "careertwin_csrf"
CSRF_HEADER_NAME = "X-CSRF-Token"
SESSION_COOKIE_SECURE, SESSION_COOKIE_SAMESITE = get_session_cookie_settings()
ALLOWED_ORIGINS = set(get_cors_origins())


def _set_auth_cookies(response: Response, token: str) -> str:
    csrf_token = secrets.token_urlsafe(32)
    cookie_options = {
        "max_age": JWT_EXPIRY_SECONDS,
        "secure": SESSION_COOKIE_SECURE,
        "samesite": SESSION_COOKIE_SAMESITE,
        "path": "/api",
    }
    response.set_cookie(
        SESSION_COOKIE_NAME,
        token,
        httponly=True,
        **cookie_options,
    )
    response.set_cookie(
        CSRF_COOKIE_NAME,
        csrf_token,
        httponly=True,
        **cookie_options,
    )
    response.headers["Cache-Control"] = "no-store"
    return csrf_token


def _clear_auth_cookies(response: Response) -> None:
    for cookie_name in (SESSION_COOKIE_NAME, CSRF_COOKIE_NAME):
        response.delete_cookie(
            cookie_name,
            path="/api",
            secure=SESSION_COOKIE_SECURE,
            httponly=True,
            samesite=SESSION_COOKIE_SAMESITE,
        )


def _require_allowed_origin(request: Request) -> None:
    origin = request.headers.get("origin", "").rstrip("/")
    if not origin or origin not in ALLOWED_ORIGINS:
        raise HTTPException(status_code=403, detail="Request origin is not allowed.")


def _require_csrf_token(request: Request) -> None:
    cookie_token = request.cookies.get(CSRF_COOKIE_NAME, "")
    header_token = request.headers.get(CSRF_HEADER_NAME, "")
    if (
        not cookie_token
        or not header_token
        or not hmac.compare_digest(cookie_token, header_token)
    ):
        raise HTTPException(status_code=403, detail="CSRF token is missing or invalid.")


def _session_user_id(request: Request) -> str:
    token = request.cookies.get(SESSION_COOKIE_NAME, "")
    decoded = auth_engine.decode_jwt_token(token)
    if not decoded or "user_id" not in decoded:
        raise HTTPException(status_code=401, detail="Invalid or expired session.")
    return decoded["user_id"]


def _oauth_state_cookie_name(provider: str) -> str:
    return f"careertwin_oauth_state_{provider}"


def _oauth_result_redirect(
    frontend_url: str,
    *,
    provider: str,
    token: Optional[str] = None,
    error: Optional[str] = None,
    clear_state_cookie: bool = False,
    secure_cookie: bool = False,
):
    params = {}
    if token:
        params["auth_provider"] = provider
        params["auth_success"] = "1"
    elif error:
        params["auth_error"] = error
    response = RedirectResponse(
        url=f"{frontend_url}#{urllib.parse.urlencode(params)}",
        status_code=303,
    )
    response.headers["Referrer-Policy"] = "no-referrer"
    if token:
        _set_auth_cookies(response, token)
    if clear_state_cookie:
        response.delete_cookie(
            _oauth_state_cookie_name(provider),
            path="/api/auth",
            secure=secure_cookie,
            httponly=True,
            samesite="lax",
        )
    return response


def _oauth_state_is_valid(request: Request, provider: str, state: Optional[str]) -> bool:
    cookie_state = request.cookies.get(_oauth_state_cookie_name(provider), "")
    return bool(
        state
        and cookie_state
        and hmac.compare_digest(state.encode("utf-8"), cookie_state.encode("utf-8"))
    )

# Pydantic Models
class SignupInput(BaseModel):
    email: str
    name: str
    password: str

class LoginInput(BaseModel):
    email: str
    password: str

class CustomSkillInput(BaseModel):
    id: str
    label: str
    category: str
    difficulty: int = 2
    hours: int = 35
    demand: float = 0.85
    tier1_weight: float = 0.80
    description: str = ""
    prerequisites: List[str] = Field(default_factory=list)
    resources: List[Dict[str, str]] = Field(default_factory=list)

class CustomRoleInput(BaseModel):
    id: str
    title: str
    category: str
    base_salary_min: float = 10.0
    base_salary_max: float = 30.0
    required_skills: List[str] = Field(default_factory=list)
    description: str = ""

class StudentProfileInput(BaseModel):
    college_tier: int = Field(2, ge=1, le=3)
    cgpa: float = Field(7.5, ge=4.0, le=10.0)
    dsa_problems: int = Field(100, ge=0, le=1500)
    github_repos: int = Field(3, ge=0, le=50)
    github_commits: int = Field(120, ge=0, le=5000)
    internships: int = Field(0, ge=0, le=5)
    project_complexity: float = Field(4.5, ge=1.0, le=10.0)
    skills: List[str] = Field(default_factory=list, max_length=100)

class SaveTwinInput(BaseModel):
    twin_state: StudentProfileInput

class ProgressEventInput(BaseModel):
    milestone_id: str = Field(min_length=1, max_length=100)
    milestone_type: str = Field(min_length=1, max_length=50)
    status: Literal["user_reported", "withdrawn"]
    evidence_text: Optional[str] = Field(default=None, max_length=500)

class PathOptimizationInput(BaseModel):
    profile: StudentProfileInput
    target_role: str = "Backend Systems Engineer"
    timeline_months: int = Field(4, ge=1, le=12)
    daily_hours: float = Field(2.5, ge=0.5, le=10.0)
    completed_milestone_ids: List[str] = Field(default_factory=list, max_length=100)

class ResumeTextInput(BaseModel):
    text: str = Field(min_length=10, max_length=MAX_RESUME_TEXT_CHARACTERS)

class AIResumeSkillInput(ResumeTextInput):
    consent_to_external_processing: bool = False


# Sample Archetypes
SAMPLE_ARCHETYPES = [
    {
        "id": "tier3_backend_striver",
        "name": "Arjun (Tier-3 College -> Backend Focus)",
        "description": "Solid Java basics and DSA practice, aiming for ₹12+ LPA Product Company Backend roles.",
        "profile": {
            "college_tier": 3,
            "cgpa": 7.8,
            "dsa_problems": 160,
            "github_repos": 4,
            "github_commits": 180,
            "internships": 0,
            "project_complexity": 5.0,
            "skills": ["java", "dsa_basics", "dsa_trees_graphs", "sql_relational", "linux_git", "spring_boot"]
        }
    },
    {
        "id": "fullstack_frontend_transition",
        "name": "Priya (React Developer -> Fullstack Systems)",
        "description": "Skilled in frontend, wants to break into modern Fullstack & Cloud engineering.",
        "profile": {
            "college_tier": 2,
            "cgpa": 8.4,
            "dsa_problems": 90,
            "github_repos": 7,
            "github_commits": 350,
            "internships": 1,
            "project_complexity": 6.5,
            "skills": ["javascript", "typescript", "react", "tailwind_ui", "nextjs", "nodejs_express", "sql_relational"]
        }
    },
    {
        "id": "aiml_researcher",
        "name": "Rohan (AI / ML & GenAI Aspirant)",
        "description": "Python, data science, and PyTorch foundation looking for ML Engineer / MLOps positions.",
        "profile": {
            "college_tier": 2,
            "cgpa": 8.7,
            "dsa_problems": 120,
            "github_repos": 5,
            "github_commits": 220,
            "internships": 1,
            "project_complexity": 7.0,
            "skills": ["python", "numpy_pandas", "ml_basics", "deep_learning", "llms_genai", "fastapi_django"]
        }
    },
    {
        "id": "cloud_systems_engineer",
        "name": "Ananya (DevOps & Cloud Systems)",
        "description": "Linux, Docker, and CI/CD enthusiast pursuing Cloud Architect & SRE career tracks.",
        "profile": {
            "college_tier": 2,
            "cgpa": 8.1,
            "dsa_problems": 110,
            "github_repos": 6,
            "github_commits": 310,
            "internships": 1,
            "project_complexity": 6.0,
            "skills": ["linux_git", "docker", "kubernetes", "ci_cd_aws", "go", "system_design"]
        }
    }
]


@router.get("/health")
def health_check():
    return {"status": "online", "system": "CareerTwinX Engine", "version": "2.0.0-dynamic"}


@router.get("/archetypes")
def get_archetypes():
    return {"archetypes": SAMPLE_ARCHETYPES}


# ----------------------------------------------------
# Dynamic Skills & Knowledge Graph Endpoints
# ----------------------------------------------------

@router.get("/skills")
def get_all_skills(q: Optional[str] = None, category: Optional[str] = None):
    """Dynamically returns skills with optional live search and category filters."""
    if q:
        results = ckg_engine.search_skills(q)
    else:
        results = ckg_engine.get_all_skills()

    if category and category != "All":
        results = [s for s in results if s.get("category") == category]

    return {"status": "success", "count": len(results), "skills": results}


@router.post("/skills")
def create_custom_skill(payload: CustomSkillInput):
    """Creates a new skill node in PostgreSQL and incorporates it into the DAG."""
    try:
        created = ckg_engine.add_custom_skill(
            skill_id=payload.id,
            label=payload.label,
            category=payload.category,
            difficulty=payload.difficulty,
            hours=payload.hours,
            demand=payload.demand,
            tier1_weight=payload.tier1_weight,
            description=payload.description,
            prerequisites=payload.prerequisites,
            resources=payload.resources
        )
        return {"status": "success", "created_skill": created}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/knowledge-graph")
def get_knowledge_graph():
    """Returns all nodes and prerequisite edges of the Career Knowledge Graph."""
    return {
        "skills": ckg_engine.get_all_skills(),
        "dependencies": ckg_engine.get_all_edges()
    }


@router.get("/learning-resources")
def search_learning_resources(
    q: Optional[str] = Query(default=None, min_length=1, max_length=100),
    skill_id: Optional[str] = Query(default=None, max_length=100),
    resource_type: Optional[str] = Query(default=None, max_length=50),
    limit: int = Query(default=50, ge=1, le=100),
):
    """Search the curated resource-link catalog; source pages are not copied."""
    clauses = []
    params: dict[str, Any] = {"limit": limit}
    if q is not None:
        term = q.strip().lower()
        if not term:
            raise HTTPException(status_code=422, detail="Search text cannot be blank.")
        escaped_term = term.replace("!", "!!").replace("%", "!%").replace("_", "!_")
        clauses.append(
            "(lower(r.title) LIKE :query ESCAPE '!' "
            "OR lower(r.source_domain) LIKE :query ESCAPE '!' "
            "OR lower(s.label) LIKE :query ESCAPE '!')"
        )
        params["query"] = f"%{escaped_term}%"
    if skill_id:
        clauses.append("slr.skill_id = :skill_id")
        params["skill_id"] = skill_id
    if resource_type:
        clauses.append("lower(r.resource_type) = :resource_type")
        params["resource_type"] = resource_type.strip().lower()

    where_clause = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    connection = get_db()
    try:
        rows = connection.execute(
            f"""
            SELECT r.id, r.title, r.url, r.resource_type, r.source_domain,
                   r.created_at, slr.catalog_origin, s.id AS skill_id,
                   s.label AS skill_label
            FROM learning_resources AS r
            JOIN skill_learning_resources AS slr ON slr.resource_id = r.id
            JOIN skills AS s ON s.id = slr.skill_id
            {where_clause}
            ORDER BY s.label, r.title
            LIMIT :limit
            """,
            params,
        ).fetchall()
    except (OperationalError, ProgrammingError) as error:
        logger.exception("Learning-resource catalog schema is unavailable.")
        raise HTTPException(
            status_code=503,
            detail=(
                "Learning resources are not initialized. Run "
                "'alembic upgrade head' from the backend directory."
            ),
        ) from error
    finally:
        connection.close()

    return {
        "status": "success",
        "count": len(rows),
        "catalog_note": (
            "Links are curated seed metadata. Source pages are not stored, and "
            "availability, licensing, and instructional quality are not verified."
        ),
        "resources": [
            {
                "id": row["id"],
                "title": row["title"],
                "url": row["url"],
                "type": row["resource_type"],
                "source_domain": row["source_domain"],
                "catalog_origin": row["catalog_origin"],
                "cataloged_at": row["created_at"],
                "skill": {"id": row["skill_id"], "label": row["skill_label"]},
            }
            for row in rows
        ],
    }


# ----------------------------------------------------
# Dynamic Career Roles Endpoints
# ----------------------------------------------------

@router.get("/roles")
def get_all_roles():
    """Queries all career roles from PostgreSQL."""
    conn = get_db()
    rows = conn.execute("SELECT * FROM career_roles ORDER BY created_at ASC").fetchall()
    roles = []
    for r in rows:
        req_skills = json.loads(r["required_skills_json"]) if r["required_skills_json"] else []
        roles.append({
            "id": r["id"],
            "title": r["title"],
            "category": r["category"],
            "required_skills": req_skills,
            "description": r["description"]
        })
    conn.close()
    return {"status": "success", "roles": roles}


@router.post("/roles")
def create_custom_role(payload: CustomRoleInput):
    """Creates a new customizable engineering role."""
    conn = get_db()
    cur_time = time.time()
    with conn:
        conn.execute("""
            INSERT INTO career_roles 
            (id, title, category, base_salary_min, base_salary_max, required_skills_json, description, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE SET
                title = EXCLUDED.title,
                category = EXCLUDED.category,
                base_salary_min = EXCLUDED.base_salary_min,
                base_salary_max = EXCLUDED.base_salary_max,
                required_skills_json = EXCLUDED.required_skills_json,
                description = EXCLUDED.description,
                created_at = EXCLUDED.created_at
        """, (payload.id, payload.title, payload.category, payload.base_salary_min, payload.base_salary_max, json.dumps(payload.required_skills), payload.description, cur_time))
    conn.close()
    return {"status": "success", "message": "Career role created successfully."}


# ----------------------------------------------------
@router.get("/analytics/job-postings")
def get_job_postings(limit: int = Query(default=50, ge=1, le=100)):
    """Return active, source-attributed postings and the ingestion freshness state."""
    conn = get_db()
    now = time.time()
    try:
        with conn:
            latest_run = conn.execute(
                """
                SELECT id, status, started_at, completed_at, error_message
                FROM job_ingestion_runs
                WHERE provider = :provider
                ORDER BY started_at DESC
                LIMIT 1
                """,
                {"provider": PROVIDER},
            ).fetchone()
            latest_success = conn.execute(
                """
                SELECT completed_at
                FROM job_ingestion_runs
                WHERE provider = :provider AND status = 'succeeded'
                ORDER BY completed_at DESC
                LIMIT 1
                """,
                {"provider": PROVIDER},
            ).fetchone()
            rows = conn.execute(
                """
                SELECT source_job_id, source_url, title, company_name, location,
                       region, job_level, employment_types_json, industries_json,
                       salary_min, salary_max, salary_currency, salary_period,
                       excerpt, published_at, source_status, retrieved_at
                FROM job_postings
                WHERE provider = :provider
                  AND region = 'apac'
                  AND industry_filter = 'engineering'
                  AND source_status = 'active'
                  AND source_status_checked_at >= :status_fresh_after
                ORDER BY published_at DESC, retrieved_at DESC
                LIMIT :limit
                """,
                {
                    "provider": PROVIDER,
                    "limit": limit,
                    "status_fresh_after": now - 24 * 60 * 60,
                },
            ).fetchall()
    except (OperationalError, ProgrammingError) as error:
        logger.exception("Job-posting schema is unavailable.")
        raise HTTPException(
            status_code=503,
            detail="Job listings are not initialized. Run 'alembic upgrade head' from the backend directory.",
        ) from error
    finally:
        conn.close()

    last_success_at = latest_success["completed_at"] if latest_success else None
    last_run_status = latest_run["status"] if latest_run else None
    if latest_run is None:
        data_status = "not_ingested"
    elif last_run_status == "running":
        data_status = "syncing"
    elif last_success_at is None:
        data_status = "failed"
    elif now - last_success_at > 24 * 60 * 60:
        data_status = "stale"
    elif last_run_status == "failed":
        data_status = "degraded"
    else:
        data_status = "ready"

    jobs = [
        {
            "id": row["source_job_id"],
            "url": row["source_url"],
            "title": row["title"],
            "company_name": row["company_name"],
            "location": row["location"],
            "region": row["region"],
            "level": row["job_level"],
            "employment_types": json.loads(row["employment_types_json"]),
            "industries": json.loads(row["industries_json"]),
            "salary_min": row["salary_min"],
            "salary_max": row["salary_max"],
            "salary_currency": row["salary_currency"],
            "salary_period": row["salary_period"],
            "excerpt": row["excerpt"],
            "published_at": row["published_at"],
            "retrieved_at": row["retrieved_at"],
        }
        for row in rows
    ]
    return {
        "status": "success",
        "data_status": data_status,
        "count": len(jobs),
        "source": {
            "provider": PROVIDER,
            "name": "Jobicy",
            "url": JOBICY_URL,
            "documentation_url": JOBICY_DOCS_URL,
            "region": "apac",
            "industry_filter": "engineering",
            "attribution_required": True,
            "last_success_at": last_success_at,
            "last_run_status": last_run_status,
            "last_run_error": latest_run["error_message"] if latest_run else None,
            "stale_after_hours": 24,
        },
        "jobs": jobs,
    }


# ----------------------------------------------------
# Candidate Profile and Optimization Endpoints
# ----------------------------------------------------

def _role_skill_coverage(profile_skills: List[str]) -> List[Dict[str, Any]]:
    connection = get_db()
    try:
        rows = connection.execute(
            """
            SELECT id, title, required_skills_json
            FROM career_roles
            ORDER BY title
            """
        ).fetchall()
    finally:
        connection.close()

    listed_skills = set(profile_skills)
    role_coverage = []
    for row in rows:
        required = list(dict.fromkeys(json.loads(row["required_skills_json"] or "[]")))
        matched = [skill_id for skill_id in required if skill_id in listed_skills]
        missing = [skill_id for skill_id in required if skill_id not in listed_skills]
        role_coverage.append(
            {
                "role_id": row["id"],
                "title": row["title"],
                "required_skill_count": len(required),
                "matched_skill_count": len(matched),
                "coverage_percent": round(len(matched) / len(required) * 100, 1)
                if required
                else None,
                "matched_skill_ids": matched,
                "missing_skill_ids": missing,
            }
        )
    return role_coverage


@router.post("/twin/profile-overview")
def get_candidate_profile_overview(profile: StudentProfileInput):
    prof_dict = profile.model_dump()
    coverage = ckg_engine.calculate_domain_coverage(prof_dict.get("skills", []))
    eligible_next = ckg_engine.get_eligible_next_skills(prof_dict.get("skills", []))

    return {
        "status": "success",
        "profile": prof_dict,
        "domain_coverage": coverage,
        "eligible_next_skills": eligible_next,
        "role_skill_coverage": _role_skill_coverage(prof_dict.get("skills", [])),
    }


@router.post("/twin/optimize-path")
def optimize_career_roadmap(payload: PathOptimizationInput):
    prof_dict = payload.profile.model_dump()
    try:
        roadmap = path_optimizer.optimize_roadmap(
            profile=prof_dict,
            target_role=payload.target_role,
            timeline_months=payload.timeline_months,
            daily_hours=payload.daily_hours,
            completed_milestone_ids=payload.completed_milestone_ids,
        )
    except RoleRequirementsNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    return {
        "status": "success",
        "roadmap": roadmap
    }


@router.post("/twin/parse-resume-text")
def parse_resume_text(payload: ResumeTextInput):
    parsed = profile_parser.parse_text_profile(payload.text)
    return {
        "status": "success",
        "extracted_profile": parsed
    }


@router.get("/ai/status")
def get_ai_status():
    try:
        provider = get_ai_provider()
    except AIProviderConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    return {
        "configured": provider is not None,
        "provider": "openai-compatible",
        "model": provider.model if provider else None,
        "resume_text_sent_only_after_consent": True,
    }


@router.post("/twin/ai/extract-resume-skills")
def extract_resume_skills_with_ai(payload: AIResumeSkillInput, request: Request):
    _require_allowed_origin(request)
    user_id = _session_user_id(request)
    _require_csrf_token(request)
    if not payload.consent_to_external_processing:
        raise HTTPException(
            status_code=400,
            detail="Explicit consent is required before sending resume text to the configured AI provider.",
        )
    try:
        provider = get_ai_provider()
    except AIProviderConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    if provider is None:
        raise HTTPException(
            status_code=503,
            detail="AI-assisted extraction is not configured on this server.",
        )
    retry_after = ai_extraction_rate_limiter.claim(user_id)
    if retry_after is not None:
        raise HTTPException(
            status_code=429,
            detail="AI extraction limit reached; try again later.",
            headers={"Retry-After": str(retry_after)},
        )

    available_skills = [
        {"id": skill["id"], "label": skill["label"]}
        for skill in ckg_engine.get_all_skills()
    ]
    try:
        extracted_skills = provider.extract_resume_skills(
            payload.text, available_skills
        )
    except AIProviderError as error:
        logger.warning("AI resume extraction failed: %s", error)
        raise HTTPException(status_code=502, detail=str(error)) from error

    return {
        "status": "success",
        "prompt_version": PROMPT_VERSION,
        "review_required": True,
        "skills": extracted_skills,
        "notice": (
            "AI suggestions are not applied automatically. Review each exact text "
            "excerpt and select only skills you confirm."
        ),
    }


@router.post("/twin/upload-resume-pdf")
async def upload_resume_pdf(file: UploadFile = File(...)):
    filename = file.filename or ""
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF resumes are supported.")

    contents = await file.read(MAX_RESUME_PDF_BYTES + 1)
    if len(contents) > MAX_RESUME_PDF_BYTES:
        raise HTTPException(status_code=413, detail="PDF resume exceeds the 5 MB upload limit.")
    if not contents.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Uploaded file is not a valid PDF.")

    try:
        raw_text = profile_parser.parse_pdf_bytes(contents)
        parsed = profile_parser.parse_text_profile(raw_text)
        return {
            "status": "success",
            "filename": filename,
            "extracted_profile": parsed
        }
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        logger.exception("Unexpected error parsing uploaded resume PDF.")
        raise HTTPException(status_code=500, detail="Failed to parse PDF resume.") from error


# ----------------------------------------------------
# Authentication Endpoints
# ----------------------------------------------------

@router.post("/auth/signup")
def signup_user(payload: SignupInput, request: Request, response: Response):
    _require_allowed_origin(request)
    try:
        res = auth_engine.register_user(
            email=payload.email,
            name=payload.name,
            password=payload.password
        )
        csrf_token = _set_auth_cookies(response, res["token"])
        return {
            "status": "success",
            "data": {"user": res["user"], "csrf_token": csrf_token},
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Registration failed: {str(e)}")


@router.post("/auth/login")
def login_user(payload: LoginInput, request: Request, response: Response):
    _require_allowed_origin(request)
    try:
        res = auth_engine.login_user(
            email=payload.email,
            password=payload.password
        )
        csrf_token = _set_auth_cookies(response, res["token"])
        return {
            "status": "success",
            "data": {"user": res["user"], "csrf_token": csrf_token},
        }
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Login failed: {str(e)}")


@router.get("/auth/oauth-config")
def get_oauth_config_status():
    """Returns which OAuth providers are configured so the frontend can adapt."""
    return {
        "google_configured": auth_engine.is_oauth_configured("google"),
        "github_configured": auth_engine.is_oauth_configured("github")
    }


# ---- Real Google OAuth 2.0 Flow ----

@router.get("/auth/google")
def google_oauth_redirect():
    """Redirects user to Google's OAuth 2.0 consent screen."""
    if not auth_engine.is_oauth_configured("google"):
        raise HTTPException(status_code=400, detail="Google OAuth is not configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in your environment.")
    cfg = auth_engine.get_oauth_config()
    redirect_uri = cfg["google_redirect_uri"]
    state = secrets.token_urlsafe(32)
    auth_url = auth_engine.get_google_auth_url(redirect_uri, state)
    response = RedirectResponse(url=auth_url)
    response.set_cookie(
        _oauth_state_cookie_name("google"),
        state,
        max_age=OAUTH_STATE_TTL_SECONDS,
        httponly=True,
        secure=redirect_uri.startswith("https://"),
        samesite="lax",
        path="/api/auth",
    )
    return response


@router.get("/auth/google/callback")
def google_oauth_callback(
    request: Request,
    code: Optional[str] = None,
    state: Optional[str] = None,
    error: Optional[str] = None,
):
    """Handles the callback from Google after user grants consent."""
    cfg = auth_engine.get_oauth_config()
    frontend_url = cfg["frontend_url"]
    redirect_uri = cfg["google_redirect_uri"]

    if not _oauth_state_is_valid(request, "google", state):
        return _oauth_result_redirect(
            frontend_url,
            provider="google",
            error="oauth_state_invalid",
            clear_state_cookie=True,
            secure_cookie=redirect_uri.startswith("https://"),
        )
    if error:
        return _oauth_result_redirect(
            frontend_url,
            provider="google",
            error="oauth_denied",
            clear_state_cookie=True,
            secure_cookie=redirect_uri.startswith("https://"),
        )
    if not code:
        return _oauth_result_redirect(
            frontend_url,
            provider="google",
            error="oauth_missing_code",
            clear_state_cookie=True,
            secure_cookie=redirect_uri.startswith("https://"),
        )

    try:
        google_profile = auth_engine.exchange_google_code(code, redirect_uri)
        res = auth_engine.oauth_login(
            provider="google",
            email=google_profile["email"],
            name=google_profile["name"],
            avatar_url=google_profile["avatar_url"]
        )
        return _oauth_result_redirect(
            frontend_url,
            provider="google",
            token=res["token"],
            clear_state_cookie=True,
            secure_cookie=redirect_uri.startswith("https://"),
        )
    except Exception:
        logger.exception("Google OAuth callback failed")
        return _oauth_result_redirect(
            frontend_url,
            provider="google",
            error="oauth_failed",
            clear_state_cookie=True,
            secure_cookie=redirect_uri.startswith("https://"),
        )


# ---- Real GitHub OAuth Flow ----

@router.get("/auth/github")
def github_oauth_redirect():
    """Redirects user to GitHub's OAuth authorization screen."""
    if not auth_engine.is_oauth_configured("github"):
        raise HTTPException(status_code=400, detail="GitHub OAuth is not configured. Set GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET in your environment.")
    cfg = auth_engine.get_oauth_config()
    redirect_uri = cfg["github_redirect_uri"]
    state = secrets.token_urlsafe(32)
    auth_url = auth_engine.get_github_auth_url(state)
    response = RedirectResponse(url=auth_url)
    response.set_cookie(
        _oauth_state_cookie_name("github"),
        state,
        max_age=OAUTH_STATE_TTL_SECONDS,
        httponly=True,
        secure=redirect_uri.startswith("https://"),
        samesite="lax",
        path="/api/auth",
    )
    return response


@router.get("/auth/github/callback")
def github_oauth_callback(
    request: Request,
    code: Optional[str] = None,
    state: Optional[str] = None,
    error: Optional[str] = None,
):
    """Handles the callback from GitHub after user grants consent."""
    cfg = auth_engine.get_oauth_config()
    frontend_url = cfg["frontend_url"]
    redirect_uri = cfg["github_redirect_uri"]

    if not _oauth_state_is_valid(request, "github", state):
        return _oauth_result_redirect(
            frontend_url,
            provider="github",
            error="oauth_state_invalid",
            clear_state_cookie=True,
            secure_cookie=redirect_uri.startswith("https://"),
        )
    if error:
        return _oauth_result_redirect(
            frontend_url,
            provider="github",
            error="oauth_denied",
            clear_state_cookie=True,
            secure_cookie=redirect_uri.startswith("https://"),
        )
    if not code:
        return _oauth_result_redirect(
            frontend_url,
            provider="github",
            error="oauth_missing_code",
            clear_state_cookie=True,
            secure_cookie=redirect_uri.startswith("https://"),
        )

    try:
        github_profile = auth_engine.exchange_github_code(code)
        res = auth_engine.oauth_login(
            provider="github",
            email=github_profile["email"],
            name=github_profile["name"],
            avatar_url=github_profile["avatar_url"]
        )
        return _oauth_result_redirect(
            frontend_url,
            provider="github",
            token=res["token"],
            clear_state_cookie=True,
            secure_cookie=redirect_uri.startswith("https://"),
        )
    except Exception:
        logger.exception("GitHub OAuth callback failed")
        return _oauth_result_redirect(
            frontend_url,
            provider="github",
            error="oauth_failed",
            clear_state_cookie=True,
            secure_cookie=redirect_uri.startswith("https://"),
        )


@router.get("/auth/me")
def get_current_user_profile(request: Request, response: Response):
    user_id = _session_user_id(request)
    user = auth_engine.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User account not found.")

    csrf_token = request.cookies.get(CSRF_COOKIE_NAME, "")
    if not csrf_token:
        raise HTTPException(status_code=401, detail="Session CSRF token is missing.")
    response.headers["Cache-Control"] = "no-store"
    return {"status": "success", "user": user, "csrf_token": csrf_token}


@router.post("/auth/logout")
def logout_user(request: Request, response: Response):
    _require_allowed_origin(request)
    if request.cookies.get(SESSION_COOKIE_NAME):
        _require_csrf_token(request)
    _clear_auth_cookies(response)
    response.headers["Cache-Control"] = "no-store"
    return {"status": "success"}


@router.post("/auth/save-twin")
def save_user_twin(payload: SaveTwinInput, request: Request):
    _require_allowed_origin(request)
    _require_csrf_token(request)
    user_id = _session_user_id(request)
    try:
        profile_revision = auth_engine.save_user_twin_state(
            user_id, payload.twin_state.model_dump()
        )
    except UnknownProfileSkillsError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except ProfileAccountNotFoundError as error:
        raise HTTPException(status_code=401, detail=str(error)) from error
    return {
        "status": "success",
        "message": "Digital Twin profile saved successfully.",
        "profile_revision": profile_revision,
    }


@router.get("/auth/progress-events")
def get_progress_events(
    request: Request,
    response: Response,
    limit: int = Query(default=100, ge=1, le=500),
):
    user_id = _session_user_id(request)
    response.headers["Cache-Control"] = "no-store"
    try:
        events = auth_engine.get_user_progress_events(user_id, limit)
    except ProfileAccountNotFoundError as error:
        raise HTTPException(status_code=401, detail=str(error)) from error
    return {
        "status": "success",
        "events": events,
    }


@router.post("/auth/progress-events")
def record_progress_event(payload: ProgressEventInput, request: Request):
    _require_allowed_origin(request)
    _require_csrf_token(request)
    user_id = _session_user_id(request)
    try:
        event = auth_engine.record_user_progress_event(
            user_id,
            payload.milestone_id,
            payload.milestone_type,
            payload.status,
            payload.evidence_text,
        )
    except ProfileAccountNotFoundError as error:
        raise HTTPException(status_code=401, detail=str(error)) from error
    return {"status": "success", "event": event}


@router.delete("/auth/progress-events/{event_id}")
def delete_progress_event(event_id: str, request: Request, response: Response):
    _require_allowed_origin(request)
    _require_csrf_token(request)
    user_id = _session_user_id(request)
    response.headers["Cache-Control"] = "no-store"
    try:
        deleted = auth_engine.delete_user_progress_event(user_id, event_id)
    except ProfileAccountNotFoundError as error:
        raise HTTPException(status_code=401, detail=str(error)) from error
    if not deleted:
        raise HTTPException(status_code=404, detail="Progress event not found.")
    return {"status": "success", "deleted_event_id": event_id}


@router.delete("/auth/progress-events")
def delete_all_progress_events(request: Request, response: Response):
    _require_allowed_origin(request)
    _require_csrf_token(request)
    user_id = _session_user_id(request)
    response.headers["Cache-Control"] = "no-store"
    try:
        deleted_count = auth_engine.delete_all_user_progress_events(user_id)
    except ProfileAccountNotFoundError as error:
        raise HTTPException(status_code=401, detail=str(error)) from error
    return {"status": "success", "deleted_count": deleted_count}
