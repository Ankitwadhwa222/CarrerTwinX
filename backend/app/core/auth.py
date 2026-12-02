"""
Authentication Engine for CareerTwinX
Uses PostgreSQL managed through SQLAlchemy and Alembic for Users, Skills, Dependencies,
Dynamic Career Roles, Market Trends, and User State Persistence.
"""
import hashlib
import hmac
import base64
import json
import time
import os
import secrets
from typing import Optional, Dict, Any, Tuple, List
from sqlalchemy.exc import IntegrityError, ProgrammingError
from .database import get_database_connection, load_env_file
from .learning_resources import catalog_skill_resources

load_env_file()

def _load_jwt_secret() -> bytes:
    secret = os.environ.get("CAREERTWIN_JWT_SECRET", "").strip()
    if (
        len(secret.encode("utf-8")) < 32
        or secret in {
            "careertwinx_super_secure_jwt_secret_2026",
            "replace_with_at_least_32_random_bytes",
        }
    ):
        raise RuntimeError(
            "CAREERTWIN_JWT_SECRET must be configured with at least 32 random bytes."
        )
    return secret.encode("utf-8")


class UnknownProfileSkillsError(ValueError):
    """Raised when a saved profile refers to skills absent from the catalog."""


class ProfileAccountNotFoundError(LookupError):
    """Raised when a session's account no longer exists."""


JWT_SECRET = _load_jwt_secret()
JWT_EXPIRY_SECONDS = 86400 * 7

def get_db():
    return get_database_connection()

def init_db():
    conn = get_db()
    try:
        conn.execute("SELECT id FROM skills LIMIT 0")
    except ProgrammingError as error:
        conn.close()
        raise RuntimeError(
            "CareerTwinX database schema is missing. Run 'alembic upgrade head' from the backend directory."
        ) from error

    try:
        with conn:
            _seed_default_data_if_empty(conn)
    finally:
        conn.close()

def _seed_default_data_if_empty(conn):
    count_row = conn.execute("SELECT COUNT(*) as c FROM skills").fetchone()
    count = count_row["c"] if count_row else 0
    if count > 0:
        return


    # Seed Initial Comprehensive Skills with Real Learning Resources
    initial_skills = [
        # Languages
        ("c_cpp", "C / C++ Fundamentals", "Languages", 2, 40, 0.70, 0.75,
         "Pointers, dynamic memory management, STL, and low-level system principles.",
         json.dumps([
             {"title": "C++ Reference Documentation", "url": "https://en.cppreference.com", "type": "docs"},
             {"title": "Learn C++ Interactive Tutorial", "url": "https://www.learncpp.com", "type": "course"}
         ])),
        ("java", "Java Core & OOP", "Languages", 2, 45, 0.85, 0.82,
         "Object-oriented programming, Collections, Generics, Concurrency, and JVM internals.",
         json.dumps([
             {"title": "Oracle Java Official Documentation", "url": "https://docs.oracle.com/en/java/", "type": "docs"},
             {"title": "Baeldung Core Java Guides", "url": "https://www.baeldung.com/category/java", "type": "articles"}
         ])),
        ("python", "Python Programming", "Languages", 1, 30, 0.90, 0.85,
         "Data structures, generators, async programming, and enterprise scripting.",
         json.dumps([
             {"title": "Python Official Documentation", "url": "https://docs.python.org/3/", "type": "docs"},
             {"title": "Real Python Enterprise Tutorials", "url": "https://realpython.com", "type": "articles"}
         ])),
        ("javascript", "Modern JavaScript (ES6+)", "Languages", 2, 35, 0.92, 0.80,
         "Event loop, Promises, async/await, closures, and modern web APIs.",
         json.dumps([
             {"title": "MDN Web Docs (JavaScript)", "url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript", "type": "docs"},
             {"title": "JavaScript.info Comprehensive Tutorial", "url": "https://javascript.info", "type": "course"}
         ])),
        ("typescript", "TypeScript", "Languages", 2, 25, 0.88, 0.86,
         "Static typing, generics, interfaces, and scalable frontend/backend codebases.",
         json.dumps([
             {"title": "TypeScript Official Handbook", "url": "https://www.typescriptlang.org/docs/", "type": "docs"},
             {"title": "Total TypeScript Cheatsheets", "url": "https://www.totaltypescript.com", "type": "articles"}
         ])),
        ("go", "Golang (Go Language)", "Languages", 2, 35, 0.88, 0.92,
         "Goroutines, channels, interfaces, memory allocation, and high-concurrency microservices.",
         json.dumps([
             {"title": "Go Official Documentation & Tour", "url": "https://go.dev/doc/", "type": "docs"},
             {"title": "Gophercises Hands-On Practice", "url": "https://gophercises.com", "type": "practice"}
         ])),
        ("rust", "Rust Systems Programming", "Languages", 4, 60, 0.86, 0.94,
         "Ownership, borrowing, lifetimes, fearless concurrency, and zero-cost abstractions.",
         json.dumps([
             {"title": "The Rust Programming Language Book", "url": "https://doc.rust-lang.org/book/", "type": "docs"},
             {"title": "Rust by Example", "url": "https://doc.rust-lang.org/rust-by-example/", "type": "practice"}
         ])),

        # DSA & Problem Solving
        ("dsa_basics", "DSA: Arrays, Strings, Lists", "DSA & Problem Solving", 2, 40, 0.95, 0.90,
         "Time/space complexity, two pointers, sliding window, prefix sums, and recursion.",
         json.dumps([
             {"title": "LeetCode 75 Curated Study Plan", "url": "https://leetcode.com/studyplan/leetcode-75/", "type": "practice"},
             {"title": "NeetCode Algorithmic Roadmap", "url": "https://neetcode.io", "type": "course"}
         ])),
        ("dsa_trees_graphs", "DSA: Trees, BST, Graphs, BFS/DFS", "DSA & Problem Solving", 3, 60, 0.96, 0.94,
         "Binary trees, BST, Dijkstra, topological sort, Disjoint Set Union, and graph modeling.",
         json.dumps([
             {"title": "Striver's SDE Sheet - Graphs & Trees", "url": "https://takeuforward.org/interviews/strivers-sde-sheet-top-coding-interview-problems/", "type": "practice"}
         ])),
        ("dsa_dp_advanced", "DSA: Dynamic Programming & Hard", "DSA & Problem Solving", 4, 70, 0.90, 0.96,
         "1D/2D Dynamic Programming, bitmask DP, segment trees, and hard interview algorithms.",
         json.dumps([
             {"title": "CSES Problem Set (Dynamic Programming)", "url": "https://cses.fi/problemset/", "type": "practice"}
         ])),

        # Backend Engineering
        ("sql_relational", "Relational DBs (PostgreSQL/MySQL)", "Backend", 2, 35, 0.88, 0.84,
         "Complex joins, indexing strategies, ACID transactions, and query plan optimization.",
         json.dumps([
             {"title": "PostgreSQL Official Documentation", "url": "https://www.postgresql.org/docs/", "type": "docs"},
             {"title": "Use The Index, Luke (SQL Indexing Guide)", "url": "https://use-the-index-luke.com", "type": "articles"}
         ])),
        ("spring_boot", "Spring Boot & REST APIs", "Backend", 3, 50, 0.86, 0.88,
         "Spring MVC, Spring Security, Hibernate/JPA, and enterprise production services.",
         json.dumps([
             {"title": "Spring Boot Reference Documentation", "url": "https://spring.io/projects/spring-boot", "type": "docs"}
         ])),
        ("fastapi_django", "FastAPI / Django Backend", "Backend", 2, 35, 0.82, 0.80,
         "Async Python web APIs, Pydantic data validation, SQLAlchemy, and token authentication.",
         json.dumps([
             {"title": "FastAPI Official Documentation", "url": "https://fastapi.tiangolo.com", "type": "docs"}
         ])),
        ("nodejs_express", "Node.js & Express / NestJS", "Backend", 2, 35, 0.85, 0.78,
         "Event-driven architecture, middleware pipelines, and scalable JavaScript backends.",
         json.dumps([
             {"title": "Node.js Official Documentation", "url": "https://nodejs.org/en/docs", "type": "docs"}
         ])),
        ("redis_caching", "Redis & In-Memory Caching", "Backend", 2, 20, 0.84, 0.87,
         "Cache-aside pattern, pub/sub, rate limiters, distributed locks, and session stores.",
         json.dumps([
             {"title": "Redis University & Documentation", "url": "https://redis.io/docs/", "type": "docs"}
         ])),
        ("kafka_queues", "Kafka & Message Queues", "Backend", 3, 35, 0.85, 0.91,
         "Event streaming, partitions, consumer groups, offset management, and RabbitMQ/Kafka.",
         json.dumps([
             {"title": "Apache Kafka Official Documentation", "url": "https://kafka.apache.org/documentation/", "type": "docs"}
         ])),
        ("microservices", "Microservices & Distributed Systems", "Backend", 4, 50, 0.88, 0.93,
         "API Gateways, service discovery, gRPC, circuit breakers, and distributed tracing.",
         json.dumps([
             {"title": "Microservices Pattern Language by Chris Richardson", "url": "https://microservices.io", "type": "articles"}
         ])),
        ("system_design", "High-Level & Low-Level System Design", "Backend", 4, 60, 0.94, 0.98,
         "Load balancers, CDNs, database sharding, CAP theorem, and Tier-1 system architecture.",
         json.dumps([
             {"title": "The System Design Primer (GitHub)", "url": "https://github.com/donnemartin/system-design-primer", "type": "practice"}
         ])),

        # Frontend Engineering
        ("react", "React.js Ecosystem", "Frontend", 2, 45, 0.92, 0.84,
         "Components, custom hooks, context, state management, and virtual DOM reconciliation.",
         json.dumps([
             {"title": "React Official Documentation", "url": "https://react.dev", "type": "docs"}
         ])),
        ("nextjs", "Next.js & Server Components", "Frontend", 3, 35, 0.89, 0.87,
         "Server Side Rendering (SSR), App Router, API routes, and fullstack performance.",
         json.dumps([
             {"title": "Next.js Official Documentation", "url": "https://nextjs.org/docs", "type": "docs"}
         ])),
        ("tailwind_ui", "Tailwind CSS & Modern UI/UX", "Frontend", 1, 20, 0.85, 0.74,
         "Utility-first styling, CSS variables, responsive design, and glassmorphic interfaces.",
         json.dumps([
             {"title": "Tailwind CSS Documentation", "url": "https://tailwindcss.com/docs", "type": "docs"}
         ])),
        ("graphql", "GraphQL APIs & Apollo", "Frontend", 2, 30, 0.83, 0.85,
         "Schemas, queries, mutations, resolvers, Apollo Client, and efficient payload fetching.",
         json.dumps([
             {"title": "GraphQL Official Documentation", "url": "https://graphql.org/learn/", "type": "docs"}
         ])),

        # DevOps & Cloud
        ("linux_git", "Linux OS & Git Version Control", "DevOps & Cloud", 1, 25, 0.92, 0.85,
         "Shell scripting, process management, networking fundamentals, and Git workflows.",
         json.dumps([
             {"title": "Linux Command Line Basics", "url": "https://ubuntu.com/tutorials/command-line-for-beginners", "type": "tutorial"}
         ])),
        ("docker", "Docker & Containerization", "DevOps & Cloud", 2, 30, 0.90, 0.89,
         "Dockerfiles, multi-stage builds, container networking, volumes, and compose setups.",
         json.dumps([
             {"title": "Docker Official Documentation", "url": "https://docs.docker.com", "type": "docs"}
         ])),
        ("kubernetes", "Kubernetes Orchestration", "DevOps & Cloud", 4, 50, 0.84, 0.92,
         "Pods, Deployments, Services, Ingress, Helm charts, and production cluster scaling.",
         json.dumps([
             {"title": "Kubernetes Official Documentation", "url": "https://kubernetes.io/docs/", "type": "docs"}
         ])),
        ("ci_cd_aws", "CI/CD & Cloud (AWS / GCP)", "DevOps & Cloud", 3, 40, 0.88, 0.90,
         "GitHub Actions, AWS EC2/S3/Lambda, IAM policies, and infrastructure deployment.",
         json.dumps([
             {"title": "AWS Cloud Practitioner & SDE Essentials", "url": "https://aws.amazon.com/getting-started/", "type": "docs"}
         ])),

        # AI & Machine Learning
        ("numpy_pandas", "Data Analysis (NumPy, Pandas)", "AI / ML", 2, 30, 0.86, 0.80,
         "Matrix operations, dataframes, feature engineering, exploratory data analysis.",
         json.dumps([
             {"title": "Pandas Official Documentation", "url": "https://pandas.pydata.org/docs/", "type": "docs"}
         ])),
        ("ml_basics", "Machine Learning (Scikit-Learn)", "AI / ML", 3, 45, 0.87, 0.85,
         "Supervised/unsupervised algorithms, ensemble methods, and cross-validation.",
         json.dumps([
             {"title": "Scikit-Learn User Guide", "url": "https://scikit-learn.org/stable/user_guide.html", "type": "docs"}
         ])),
        ("deep_learning", "Deep Learning (PyTorch / TF)", "AI / ML", 4, 60, 0.88, 0.92,
         "Neural architectures, CNNs, RNNs, PyTorch autograd, and GPU acceleration.",
         json.dumps([
             {"title": "PyTorch Official Tutorials", "url": "https://pytorch.org/tutorials/", "type": "docs"}
         ])),
        ("llms_genai", "LLMs, RAG & GenAI Engineering", "AI / ML", 4, 50, 0.95, 0.95,
         "Transformers, Vector DBs, LangChain, RAG pipelines, and fine-tuning.",
         json.dumps([
             {"title": "Hugging Face NLP Course", "url": "https://huggingface.co/learn/nlp-course", "type": "course"}
         ])),
        ("mlops", "MLOps & Model Deployment", "AI / ML", 3, 35, 0.85, 0.90,
         "FastAPI model serving, ONNX, MLflow experiment tracking, and model monitoring.",
         json.dumps([
             {"title": "Made With ML (MLOps Production Course)", "url": "https://madewithml.com", "type": "course"}
         ]))
    ]

    cur_time = time.time()
    for s in initial_skills:
        conn.execute("""
            INSERT INTO skills (id, label, category, difficulty, hours, demand, tier1_weight, description, resources_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (s[0], s[1], s[2], s[3], s[4], s[5], s[6], s[7], s[8], cur_time))
        catalog_skill_resources(
            conn,
            skill_id=s[0],
            resources_json=s[8],
            catalog_origin="seeded_skill_resource",
        )

    # Seed Prerequisite Dependencies (Edges)
    dependencies = [
        ("java", "spring_boot"),
        ("spring_boot", "microservices"),
        ("javascript", "typescript"),
        ("javascript", "react"),
        ("javascript", "nodejs_express"),
        ("react", "nextjs"),
        ("typescript", "nextjs"),
        ("react", "graphql"),
        ("python", "fastapi_django"),
        ("python", "numpy_pandas"),
        ("go", "microservices"),
        ("rust", "system_design"),

        ("dsa_basics", "dsa_trees_graphs"),
        ("dsa_trees_graphs", "dsa_dp_advanced"),
        ("dsa_trees_graphs", "system_design"),

        ("sql_relational", "spring_boot"),
        ("sql_relational", "fastapi_django"),
        ("sql_relational", "redis_caching"),
        ("redis_caching", "microservices"),
        ("microservices", "kafka_queues"),
        ("microservices", "system_design"),

        ("linux_git", "docker"),
        ("docker", "kubernetes"),
        ("docker", "ci_cd_aws"),
        ("docker", "microservices"),
        ("docker", "mlops"),

        ("numpy_pandas", "ml_basics"),
        ("ml_basics", "deep_learning"),
        ("deep_learning", "llms_genai"),
        ("deep_learning", "mlops"),
        ("fastapi_django", "mlops")
    ]
    for u, v in dependencies:
        conn.execute("INSERT INTO skill_dependencies (source, target) VALUES (?, ?)", (u, v))

    # Seed Dynamic Career Roles
    roles = [
        ("backend_engineer", "Backend Systems Engineer", "Backend", 10.0, 32.0,
         json.dumps(["java", "spring_boot", "sql_relational", "redis_caching", "microservices", "kafka_queues", "system_design", "docker", "dsa_trees_graphs"]),
         "Build high-throughput, low-latency microservices, distributed architectures, and transaction engines."),
        ("fullstack_engineer", "Modern Full-Stack Engineer", "Fullstack", 9.0, 28.0,
         json.dumps(["javascript", "typescript", "react", "nextjs", "nodejs_express", "sql_relational", "tailwind_ui", "docker", "dsa_basics"]),
         "Develop responsive web applications, serverless backends, and full-stack cloud products."),
        ("aiml_engineer", "AI / ML & GenAI Engineer", "AI / ML", 12.0, 38.0,
         json.dumps(["python", "numpy_pandas", "ml_basics", "deep_learning", "llms_genai", "mlops", "fastapi_django", "dsa_basics"]),
         "Design generative AI pipelines, fine-tune transformer models, and deploy scalable ML services."),
        ("devops_cloud", "DevOps & Cloud Architect", "Cloud & Infra", 11.0, 34.0,
         json.dumps(["linux_git", "docker", "kubernetes", "ci_cd_aws", "microservices", "system_design", "python", "go"]),
         "Automate CI/CD pipelines, orchestrate Kubernetes clusters, and architect resilient cloud systems."),
        ("data_engineer", "Data Platforms Engineer", "Data Systems", 10.5, 30.0,
         json.dumps(["python", "sql_relational", "kafka_queues", "docker", "redis_caching", "linux_git", "dsa_basics"]),
         "Construct real-time streaming data pipelines, distributed data lakes, and ETL architectures.")
    ]
    for r in roles:
        conn.execute("""
            INSERT INTO career_roles (id, title, category, base_salary_min, base_salary_max, required_skills_json, description, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (r[0], r[1], r[2], r[3], r[4], r[5], r[6], cur_time))

    # Seed Market Trends Analytics
    trends = [
        ("llms_genai", 44.5, 24.5, 35000, json.dumps(["OpenAI", "Google", "Microsoft", "Anthropic", "Meta"])),
        ("system_design", 28.0, 22.0, 48000, json.dumps(["Amazon", "Uber", "Flipkart", "Swiggy", "Adobe"])),
        ("microservices", 22.5, 20.0, 52000, json.dumps(["Goldman Sachs", "JPMorgan", "Razorpay", "CRED"])),
        ("kubernetes", 25.0, 19.5, 31000, json.dumps(["Red Hat", "Cisco", "Oracle", "Stripe"])),
        ("dsa_trees_graphs", 18.0, 18.5, 60000, json.dumps(["Google", "Microsoft", "Amazon", "Apple", "Atlassian"])),
        ("spring_boot", 16.0, 16.0, 45000, json.dumps(["Walmart", "Morgan Stanley", "PayPal", "Target"])),
        ("nextjs", 32.0, 17.5, 28000, json.dumps(["Vercel", "Shopify", "Airbnb", "Coinbase"])),
        ("go", 35.0, 21.0, 22000, json.dumps(["Google", "Uber", "Docker", "Cloudflare"]))
    ]
    for t in trends:
        conn.execute("""
            INSERT INTO market_trends (skill_id, growth_rate, avg_salary_lpa, postings_count, top_companies_json)
            VALUES (?, ?, ?, ?, ?)
        """, (t[0], t[1], t[2], t[3], t[4]))

    conn.commit()

# Initialize DB on module import
init_db()

class AuthEngine:
    def __init__(self):
        pass

    def hash_password(self, password: str, salt: Optional[str] = None) -> Tuple[str, str]:
        if not salt:
            salt = secrets.token_hex(16)
        pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000).hex()
        return pwd_hash, salt

    def verify_password(self, password: str, salt: str, expected_hash: str) -> bool:
        computed_hash, _ = self.hash_password(password, salt)
        return hmac.compare_digest(computed_hash, expected_hash)

    def create_jwt_token(
        self, payload: Dict[str, Any], expires_in_sec: int = JWT_EXPIRY_SECONDS
    ) -> str:
        if expires_in_sec <= 0:
            raise ValueError("Token lifetime must be positive.")
        header = {"alg": "HS256", "typ": "JWT"}
        data = dict(payload)
        data["exp"] = int(time.time()) + expires_in_sec
        data["iat"] = int(time.time())

        header_b64 = base64.urlsafe_b64encode(json.dumps(header).encode('utf-8')).decode('utf-8').rstrip('=')
        payload_b64 = base64.urlsafe_b64encode(json.dumps(data).encode('utf-8')).decode('utf-8').rstrip('=')
        message = f"{header_b64}.{payload_b64}"
        signature = hmac.new(JWT_SECRET, message.encode('utf-8'), hashlib.sha256).digest()
        sig_b64 = base64.urlsafe_b64encode(signature).decode('utf-8').rstrip('=')
        return f"{message}.{sig_b64}"

    def decode_jwt_token(self, token: str) -> Optional[Dict[str, Any]]:
        try:
            parts = token.split('.')
            if len(parts) != 3:
                return None
            header_b64, payload_b64, sig_b64 = parts
            message = f"{header_b64}.{payload_b64}"
            expected_sig = hmac.new(JWT_SECRET, message.encode('utf-8'), hashlib.sha256).digest()
            expected_sig_b64 = base64.urlsafe_b64encode(expected_sig).decode('utf-8').rstrip('=')

            if not hmac.compare_digest(sig_b64, expected_sig_b64):
                return None

            header_padded = header_b64 + '=' * (-len(header_b64) % 4)
            header = json.loads(base64.urlsafe_b64decode(header_padded.encode('utf-8')))
            if header != {"alg": "HS256", "typ": "JWT"}:
                return None

            payload_padded = payload_b64 + '=' * (-len(payload_b64) % 4)
            payload_json = base64.urlsafe_b64decode(payload_padded.encode('utf-8')).decode('utf-8')
            payload = json.loads(payload_json)

            if (
                not isinstance(payload, dict)
                or isinstance(payload.get("exp"), bool)
                or not isinstance(payload.get("exp"), (int, float))
            ):
                return None
            if payload["exp"] <= time.time():
                return None
            return payload
        except Exception:
            return None

    def register_user(self, email: str, name: str, password: str) -> Dict[str, Any]:
        email_clean = email.strip().lower()
        if not email_clean or not name or not password:
            raise ValueError("Email, name, and password are required.")
        if len(password) < 6:
            raise ValueError("Password must be at least 6 characters.")

        pwd_hash, salt = self.hash_password(password)
        user_id = f"usr_{secrets.token_hex(8)}"
        created_at = time.time()
        avatar = f"https://api.dicebear.com/7.x/bottts/svg?seed={user_id}"

        conn = get_db()
        try:
            with conn:
                conn.execute("""
                    INSERT INTO users (id, email, name, password_hash, salt, provider, avatar_url, created_at)
                    VALUES (?, ?, ?, ?, ?, 'local', ?, ?)
                """, (user_id, email_clean, name.strip(), pwd_hash, salt, avatar, created_at))
        except IntegrityError:
            conn.close()
            raise ValueError("An account with this email already exists.")
        conn.close()

        token = self.create_jwt_token({"user_id": user_id, "email": email_clean, "name": name})
        return {
            "user": {
                "id": user_id,
                "email": email_clean,
                "name": name,
                "avatar_url": avatar,
                "provider": "local"
            },
            "token": token
        }

    def login_user(self, email: str, password: str) -> Dict[str, Any]:
        email_clean = email.strip().lower()
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email_clean,)).fetchone()
        conn.close()

        if not user or not user["password_hash"] or not user["salt"]:
            raise ValueError("Invalid email or password.")
        if not self.verify_password(password, user["salt"], user["password_hash"]):
            raise ValueError("Invalid email or password.")

        token = self.create_jwt_token({"user_id": user["id"], "email": user["email"], "name": user["name"]})
        twin_state = json.loads(user["twin_state"]) if user["twin_state"] else None

        return {
            "user": {
                "id": user["id"],
                "email": user["email"],
                "name": user["name"],
                "avatar_url": user["avatar_url"],
                "provider": user["provider"],
                "twin_state": twin_state
            },
            "token": token
        }

    def oauth_login(self, provider: str, email: str, name: str, avatar_url: Optional[str] = None) -> Dict[str, Any]:
        email_clean = email.strip().lower()
        provider = provider.lower()
        if provider not in {"google", "github"} or not email_clean or not name.strip():
            raise ValueError("OAuth provider, verified email, and name are required.")
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email_clean,)).fetchone()

        if user:
            user_id = user["id"]
            with conn:
                conn.execute(
                    "UPDATE users SET name = ?, avatar_url = COALESCE(?, avatar_url) WHERE id = ?",
                    (name, avatar_url, user_id)
                )
            twin_state = json.loads(user["twin_state"]) if user["twin_state"] else None
            avatar = avatar_url or user["avatar_url"]
        else:
            user_id = f"usr_{secrets.token_hex(8)}"
            avatar = avatar_url or f"https://api.dicebear.com/7.x/bottts/svg?seed={user_id}"
            created_at = time.time()
            with conn:
                conn.execute("""
                    INSERT INTO users (id, email, name, provider, avatar_url, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (user_id, email_clean, name, provider, avatar, created_at))
            twin_state = None

        conn.close()
        token = self.create_jwt_token({"user_id": user_id, "email": email_clean, "name": name})

        return {
            "user": {
                "id": user_id,
                "email": email_clean,
                "name": name,
                "avatar_url": avatar,
                "provider": provider,
                "twin_state": twin_state
            },
            "token": token
        }

    # -------------------------------------------------------
    # Real OAuth Code Exchange Methods
    # -------------------------------------------------------

    def get_oauth_config(self):
        """Load OAuth credentials from environment variables."""
        load_env_file()
        return {
            "google_client_id": os.environ.get("GOOGLE_CLIENT_ID", "").strip(),
            "google_client_secret": os.environ.get("GOOGLE_CLIENT_SECRET", "").strip(),
            "github_client_id": os.environ.get("GITHUB_CLIENT_ID", "").strip(),
            "github_client_secret": os.environ.get("GITHUB_CLIENT_SECRET", "").strip(),
            "google_redirect_uri": os.environ.get(
                "GOOGLE_REDIRECT_URI",
                "http://localhost:8000/api/auth/google/callback",
            ).strip(),
            "github_redirect_uri": os.environ.get(
                "GITHUB_REDIRECT_URI",
                "http://localhost:8000/api/auth/github/callback",
            ).strip(),
            "frontend_url": os.environ.get("FRONTEND_URL", "http://localhost:5173").strip(),
        }

    def get_google_auth_url(self, redirect_uri: str, state: str) -> str:
        """Generate the Google OAuth 2.0 consent screen URL."""
        cfg = self.get_oauth_config()
        import urllib.parse
        params = urllib.parse.urlencode({
            "client_id": cfg["google_client_id"],
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "access_type": "offline",
            "prompt": "consent",
            "state": state,
        })
        return f"https://accounts.google.com/o/oauth2/v2/auth?{params}"

    def exchange_google_code(self, code: str, redirect_uri: str) -> Dict[str, Any]:
        """Exchange Google authorization code for user profile info."""
        import urllib.request, urllib.parse
        cfg = self.get_oauth_config()

        # Step 1: Exchange code for access token
        token_data = urllib.parse.urlencode({
            "code": code,
            "client_id": cfg["google_client_id"],
            "client_secret": cfg["google_client_secret"],
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code"
        }).encode("utf-8")

        req = urllib.request.Request(
            "https://oauth2.googleapis.com/token",
            data=token_data,
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        with urllib.request.urlopen(req) as resp:
            token_response = json.loads(resp.read().decode("utf-8"))

        access_token = token_response["access_token"]

        # Step 2: Fetch user profile from Google
        profile_req = urllib.request.Request(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        with urllib.request.urlopen(profile_req) as resp:
            profile_data = json.loads(resp.read().decode("utf-8"))

        if not profile_data.get("email") or not profile_data.get(
            "email_verified", profile_data.get("verified_email", False)
        ):
            raise ValueError("Google account does not have a verified email address.")

        return {
            "email": profile_data.get("email", ""),
            "name": profile_data.get("name", "Google User"),
            "avatar_url": profile_data.get("picture", ""),
            "provider": "google"
        }

    def get_github_auth_url(self, state: str) -> str:
        """Generate the GitHub OAuth authorization URL."""
        cfg = self.get_oauth_config()
        import urllib.parse
        params = urllib.parse.urlencode({
            "client_id": cfg["github_client_id"],
            "scope": "user:email read:user",
            "redirect_uri": cfg["github_redirect_uri"],
            "state": state,
        })
        return f"https://github.com/login/oauth/authorize?{params}"

    def exchange_github_code(self, code: str) -> Dict[str, Any]:
        """Exchange GitHub authorization code for user profile info."""
        import urllib.request, urllib.parse
        cfg = self.get_oauth_config()

        # Step 1: Exchange code for access token
        token_data = json.dumps({
            "client_id": cfg["github_client_id"],
            "client_secret": cfg["github_client_secret"],
            "code": code,
            "redirect_uri": cfg["github_redirect_uri"],
        }).encode("utf-8")

        req = urllib.request.Request(
            "https://github.com/login/oauth/access_token",
            data=token_data,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json"
            }
        )
        with urllib.request.urlopen(req) as resp:
            token_response = json.loads(resp.read().decode("utf-8"))

        access_token = token_response.get("access_token", "")
        if not access_token:
            raise ValueError(f"GitHub OAuth failed: {token_response.get('error_description', 'Unknown error')}")

        # Step 2: Fetch user profile from GitHub
        profile_req = urllib.request.Request(
            "https://api.github.com/user",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/vnd.github+json"
            }
        )
        with urllib.request.urlopen(profile_req) as resp:
            profile_data = json.loads(resp.read().decode("utf-8"))

        email_req = urllib.request.Request(
            "https://api.github.com/user/emails",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/vnd.github+json"
            }
        )
        with urllib.request.urlopen(email_req) as resp:
            emails = json.loads(resp.read().decode("utf-8"))
        verified_emails = [
            item for item in emails
            if item.get("verified") and item.get("email")
        ]
        email = next(
            (item["email"] for item in verified_emails if item.get("primary")),
            verified_emails[0]["email"] if verified_emails else "",
        )
        if not email:
            raise ValueError("GitHub account does not have a verified email address.")

        return {
            "email": email,
            "name": profile_data.get("name") or profile_data.get("login", "GitHub User"),
            "avatar_url": profile_data.get("avatar_url", ""),
            "provider": "github"
        }

    def is_oauth_configured(self, provider: str) -> bool:
        """Check if OAuth credentials are configured for a provider."""
        cfg = self.get_oauth_config()
        if provider == "google":
            return bool(cfg["google_client_id"] and cfg["google_client_secret"]
                        and cfg["google_client_id"] != "your_google_client_id_here")
        elif provider == "github":
            return bool(cfg["github_client_id"] and cfg["github_client_secret"]
                        and cfg["github_client_id"] != "your_github_client_id_here")
        return False

    def save_user_twin_state(
        self, user_id: str, twin_state: Dict[str, Any]
    ) -> Dict[str, Any]:
        profile_defaults = {
            "college_tier": 2,
            "cgpa": 7.5,
            "dsa_problems": 100,
            "github_repos": 3,
            "github_commits": 120,
            "internships": 0,
            "project_complexity": 4.5,
            "skills": [],
        }
        profile = {**profile_defaults, **twin_state}
        profile = {
            key: profile[key]
            for key in profile_defaults
        }
        profile["skills"] = list(dict.fromkeys(profile["skills"]))
        skill_ids = profile["skills"]
        conn = get_db()
        try:
            with conn:
                if skill_ids:
                    placeholders = ", ".join("?" for _ in skill_ids)
                    known_skills = {
                        row["id"]
                        for row in conn.execute(
                            f"SELECT id FROM skills WHERE id IN ({placeholders})",
                            tuple(skill_ids),
                        ).fetchall()
                    }
                    unknown_skills = sorted(set(skill_ids) - known_skills)
                    if unknown_skills:
                        raise UnknownProfileSkillsError(
                            "Unknown skill IDs: " + ", ".join(unknown_skills)
                        )

                updated = conn.execute(
                    "UPDATE users SET twin_state = ? WHERE id = ?",
                    (json.dumps(profile), user_id),
                )
                if updated.rowcount == 0:
                    raise ProfileAccountNotFoundError(
                        "The account for this session no longer exists."
                    )

                latest = conn.execute(
                    """
                    SELECT id, version, college_tier, cgpa, dsa_problems,
                           github_repos, github_commits, internships,
                           project_complexity
                    FROM candidate_profiles
                    WHERE user_id = ?
                    ORDER BY version DESC
                    LIMIT 1
                    """,
                    (user_id,),
                ).fetchone()
                if latest:
                    latest_skills = {
                        row["skill_id"]
                        for row in conn.execute(
                            "SELECT skill_id FROM candidate_profile_skills "
                            "WHERE candidate_profile_id = ?",
                            (latest["id"],),
                        ).fetchall()
                    }
                    profile_unchanged = all(
                        latest[field] == profile[field]
                        for field in (
                            "college_tier",
                            "cgpa",
                            "dsa_problems",
                            "github_repos",
                            "github_commits",
                            "internships",
                            "project_complexity",
                        )
                    ) and latest_skills == set(skill_ids)
                    if profile_unchanged:
                        return {
                            "id": latest["id"],
                            "version": latest["version"],
                            "created": False,
                        }

                version = latest["version"] + 1 if latest else 1
                profile_id = f"cprof_{secrets.token_hex(16)}"
                created_at = time.time()
                conn.execute(
                    """
                    INSERT INTO candidate_profiles (
                        id, user_id, version, college_tier, cgpa, dsa_problems,
                        github_repos, github_commits, internships,
                        project_complexity, source, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        profile_id,
                        user_id,
                        version,
                        profile["college_tier"],
                        profile["cgpa"],
                        profile["dsa_problems"],
                        profile["github_repos"],
                        profile["github_commits"],
                        profile["internships"],
                        profile["project_complexity"],
                        "user_input",
                        created_at,
                    ),
                )
                for skill_id in skill_ids:
                    conn.execute(
                        """
                        INSERT INTO candidate_profile_skills (
                            candidate_profile_id, skill_id, acquired_at
                        ) VALUES (?, ?, ?)
                        """,
                        (profile_id, skill_id, None),
                    )
                return {"id": profile_id, "version": version, "created": True}
        finally:
            conn.close()

    def record_user_progress_event(
        self,
        user_id: str,
        milestone_id: str,
        milestone_type: str,
        status: str,
        evidence_text: str | None = None,
    ) -> Dict[str, Any]:
        if status not in {"user_reported", "withdrawn"}:
            raise ValueError("Progress status must be user_reported or withdrawn.")

        conn = get_db()
        try:
            with conn:
                user = conn.execute(
                    "SELECT id FROM users WHERE id = ?", (user_id,)
                ).fetchone()
                if user is None:
                    raise ProfileAccountNotFoundError(
                        "The account for this session no longer exists."
                    )
                latest_profile = conn.execute(
                    """
                    SELECT id FROM candidate_profiles
                    WHERE user_id = ?
                    ORDER BY version DESC
                    LIMIT 1
                    """,
                    (user_id,),
                ).fetchone()
                profile_id = latest_profile["id"] if latest_profile else None
                evidence = {
                    "source": "roadmap_ui",
                    "verification": "self_reported",
                }
                if evidence_text and evidence_text.strip():
                    evidence["text"] = evidence_text.strip()

                event = {
                    "id": f"progress_{secrets.token_hex(16)}",
                    "user_id": user_id,
                    "milestone_id": milestone_id,
                    "milestone_type": milestone_type,
                    "status": status,
                    "evidence_json": json.dumps(
                        evidence
                    ),
                    "occurred_at": time.time(),
                }
                conn.execute(
                    """
                    INSERT INTO progress_events (
                        id, user_id, candidate_profile_id, milestone_id,
                        milestone_type, status, evidence_json, occurred_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        event["id"],
                        user_id,
                        profile_id,
                        milestone_id,
                        milestone_type,
                        status,
                        event["evidence_json"],
                        event["occurred_at"],
                    ),
                )
                return {
                    "id": event["id"],
                    "milestone_id": milestone_id,
                    "milestone_type": milestone_type,
                    "status": status,
                    "evidence": json.loads(event["evidence_json"]),
                    "candidate_profile_id": profile_id,
                    "occurred_at": event["occurred_at"],
                }
        finally:
            conn.close()

    def get_user_progress_events(
        self, user_id: str, limit: int = 100
    ) -> List[Dict[str, Any]]:
        conn = get_db()
        try:
            user = conn.execute(
                "SELECT id FROM users WHERE id = ?", (user_id,)
            ).fetchone()
            if user is None:
                raise ProfileAccountNotFoundError(
                    "The account for this session no longer exists."
                )
            rows = conn.execute(
                """
                SELECT id, candidate_profile_id, milestone_id, milestone_type, status,
                       evidence_json, occurred_at
                FROM progress_events
                WHERE user_id = ?
                ORDER BY occurred_at DESC, id DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
            return [
                {
                    "id": row["id"],
                    "milestone_id": row["milestone_id"],
                    "milestone_type": row["milestone_type"],
                    "status": row["status"],
                    "candidate_profile_id": row["candidate_profile_id"],
                    "evidence": (
                        json.loads(row["evidence_json"])
                        if row["evidence_json"]
                        else None
                    ),
                    "occurred_at": row["occurred_at"],
                }
                for row in rows
            ]
        finally:
            conn.close()

    def delete_user_progress_event(
        self, user_id: str, event_id: str
    ) -> bool:
        conn = get_db()
        try:
            with conn:
                user = conn.execute(
                    "SELECT id FROM users WHERE id = ?", (user_id,)
                ).fetchone()
                if user is None:
                    raise ProfileAccountNotFoundError(
                        "The account for this session no longer exists."
                    )
                deleted = conn.execute(
                    "DELETE FROM progress_events WHERE id = ? AND user_id = ?",
                    (event_id, user_id),
                )
                return deleted.rowcount > 0
        finally:
            conn.close()

    def delete_all_user_progress_events(self, user_id: str) -> int:
        conn = get_db()
        try:
            with conn:
                user = conn.execute(
                    "SELECT id FROM users WHERE id = ?", (user_id,)
                ).fetchone()
                if user is None:
                    raise ProfileAccountNotFoundError(
                        "The account for this session no longer exists."
                    )
                deleted = conn.execute(
                    "DELETE FROM progress_events WHERE user_id = ?",
                    (user_id,),
                )
                return deleted.rowcount
        finally:
            conn.close()

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        conn = get_db()
        user = conn.execute("SELECT id, email, name, provider, avatar_url, twin_state, created_at FROM users WHERE id = ?", (user_id,)).fetchone()
        conn.close()
        if not user:
            return None
        return {
            "id": user["id"],
            "email": user["email"],
            "name": user["name"],
            "provider": user["provider"],
            "avatar_url": user["avatar_url"],
            "twin_state": json.loads(user["twin_state"]) if user["twin_state"] else None,
            "created_at": user["created_at"]
        }


# Global auth engine instance
auth_engine = AuthEngine()
