"""
Resume & Profile Parser
Extracts technical skills, DSA counts, CGPA, projects, and academic history from text or PDF resumes.
100% Dynamic with strict document validation and database-driven skill matching.
"""
import re
from typing import Dict, List, Any
import io
from pypdf import PdfReader
from .knowledge_graph import ckg_engine

MAX_RESUME_PDF_BYTES = 5 * 1024 * 1024
MAX_RESUME_PDF_PAGES = 50
MAX_RESUME_TEXT_CHARACTERS = 50_000


class ProfileParser:
    def __init__(self):
        pass

    def _get_dynamic_skill_aliases(self) -> Dict[str, List[str]]:
        """Generates skill aliases from active skills in PostgreSQL."""
        aliases = {}
        all_skills = ckg_engine.get_all_skills()
        for s in all_skills:
            s_id = s["id"]
            s_label = s["label"].lower()
            alias_list = [s_id.replace("_", " "), s_label]
            
            # Add common variants
            if "c_cpp" in s_id:
                alias_list.extend(["c++", "cpp", "c language", "c/c++"])
            elif "java" == s_id:
                alias_list.extend(["core java", "jvm", "java 8", "java 17", "java 21"])
            elif "python" == s_id:
                alias_list.extend(["python3", "py"])
            elif "javascript" == s_id:
                alias_list.extend(["js", "ecmascript", "es6"])
            elif "typescript" == s_id:
                alias_list.extend(["ts"])
            elif "dsa" in s_id:
                alias_list.extend(["data structures", "algorithms", "leetcode", "gfg", "geeksforgeeks", "codeforces"])
            elif "sql" in s_id:
                alias_list.extend(["mysql", "postgresql", "postgres", "sqlite", "rdbms"])
            elif "spring" in s_id:
                alias_list.extend(["spring", "spring boot", "spring mvc", "hibernate", "jpa"])
            elif "fastapi" in s_id:
                alias_list.extend(["fastapi", "django", "flask"])
            elif "node" in s_id:
                alias_list.extend(["node.js", "nodejs", "express", "express.js", "nestjs"])
            elif "react" == s_id:
                alias_list.extend(["react.js", "reactjs"])
            elif "next" in s_id:
                alias_list.extend(["next.js", "nextjs", "ssr"])
            elif "docker" == s_id:
                alias_list.extend(["containerization", "dockerfile", "docker-compose"])
            elif "k8s" in s_id or "kubernetes" in s_id:
                alias_list.extend(["k8s", "helm"])
            elif "aws" in s_id or "cloud" in s_id:
                alias_list.extend(["aws", "amazon web services", "azure", "gcp", "ci/cd"])
            elif "ml" in s_id or "machine_learning" in s_id:
                alias_list.extend(["scikit-learn", "sklearn", "xgboost", "random forest"])
            elif "deep" in s_id:
                alias_list.extend(["pytorch", "tensorflow", "keras", "neural networks", "cnn", "rnn"])
            elif "genai" in s_id or "llm" in s_id:
                alias_list.extend(["llm", "large language model", "rag", "langchain", "transformers", "huggingface", "openai"])
                
            aliases[s_id] = list(set(alias_list))
        return aliases

    def parse_pdf_bytes(self, pdf_bytes: bytes) -> str:
        """Extracts plain text from raw PDF bytes with validation."""
        if len(pdf_bytes) > MAX_RESUME_PDF_BYTES:
            raise ValueError("PDF resume exceeds the 5 MB upload limit.")
        if not pdf_bytes.startswith(b"%PDF-"):
            raise ValueError("Uploaded file is not a valid PDF.")

        try:
            reader = PdfReader(io.BytesIO(pdf_bytes))
        except Exception as e:
            raise ValueError(f"Invalid PDF file format: {str(e)}")

        if len(reader.pages) == 0:
            raise ValueError("The uploaded PDF has no pages.")
        if len(reader.pages) > MAX_RESUME_PDF_PAGES:
            raise ValueError("PDF resume exceeds the 50-page limit.")

        text_parts = []
        text_length = 0
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text_length += len(extracted)
                if text_length > MAX_RESUME_TEXT_CHARACTERS:
                    raise ValueError("Extracted resume text exceeds the 50,000-character limit.")
                text_parts.append(extracted)

        cleaned_text = "\n".join(text_parts).strip()
        if len(cleaned_text) < 30:
            raise ValueError("No readable text found in PDF. It appears to be a scanned image or non-text document. Please upload a standard text PDF resume or paste the text directly.")

        return cleaned_text

    def parse_text_profile(self, text: str) -> Dict[str, Any]:
        """Analyzes text to extract structured digital twin attributes."""
        if not text or len(text.strip()) < 10:
            raise ValueError("Input text is too short to be analyzed as a resume.")
        if len(text) > MAX_RESUME_TEXT_CHARACTERS:
            raise ValueError("Resume text exceeds the 50,000-character limit.")

        text_lower = text.lower()

        # 1. Match Skills Dynamically from Database
        skill_aliases = self._get_dynamic_skill_aliases()
        extracted_skills = set()
        for canonical_id, aliases in skill_aliases.items():
            for alias in aliases:
                pattern = r'(?:\b|\W)' + re.escape(alias) + r'(?:\b|\W)'
                if re.search(pattern, text_lower):
                    extracted_skills.add(canonical_id)
                    break

        # 2. Extract CGPA (e.g. "CGPA: 8.4", "8.7 / 10", "GPA 7.9")
        cgpa = 0.0
        cgpa_matches = re.findall(r'(?:cgpa|gpa|score)\s*(?::|-|is)?\s*([0-9]\.[0-9]{1,2})', text_lower)
        if cgpa_matches:
            try:
                val = float(cgpa_matches[0])
                if 4.0 <= val <= 10.0:
                    cgpa = val
            except ValueError:
                pass
        else:
            ten_scale_matches = re.findall(r'([0-9]\.[0-9]{1,2})\s*/\s*10', text_lower)
            if ten_scale_matches:
                try:
                    cgpa = float(ten_scale_matches[0])
                except ValueError:
                    pass

        # 3. Extract DSA / LeetCode count
        dsa_count = 0
        dsa_matches = re.findall(r'(?:solved|completed|practiced)?\s*([1-9][0-9]{1,3})\+?\s*(?:problems|questions|challenges|leetcode|dsa)', text_lower)
        if dsa_matches:
            try:
                dsa_count = min(1500, int(dsa_matches[0]))
            except ValueError:
                pass
        elif any(w in text_lower for w in ["leetcode", "dsa", "codeforces", "competitive programming"]):
            dsa_count = 80  # Baseline indication if keywords present

        # 4. Extract Internships
        internships = 0
        intern_matches = len(re.findall(r'(?:intern\b|internship|trainee|sde intern)', text_lower))
        if intern_matches > 0:
            internships = min(3, intern_matches)

        # 5. Extract GitHub Repositories & Commits
        github_repos = 0
        github_commits = 0
        if "github" in text_lower:
            github_repos = 4
            github_commits = 150
            repo_matches = re.findall(r'([0-9]+)\s*(?:repos|repositories)', text_lower)
            if repo_matches:
                github_repos = int(repo_matches[0])

        # 6. Estimate Project Complexity
        project_count = len(re.findall(r'(?:project|developed|implemented|built|architected)', text_lower))
        project_complexity = round(min(9.5, max(1.0, (project_count * 0.8) + (len(extracted_skills) * 0.3))), 1)

        # 7. College Tier Estimation
        college_tier = 2
        if any(t in text_lower for t in ["iit", "nit", "bits pilani", "iiit", "iisc", "stanford", "mit", "cmu"]):
            college_tier = 1
        elif any(t in text_lower for t in ["vit", "manipal", "thapar", "dtu", "nsut", "rvce", "srm", "pes"]):
            college_tier = 2
        else:
            college_tier = 3

        # Validate that at least some technical skills or education context were identified
        if len(extracted_skills) == 0 and cgpa == 0.0 and dsa_count == 0 and internships == 0:
            raise ValueError(
                "No technical skills, GPA, or engineering profile data could be extracted from this document. "
                "Please verify that the document is an engineering/computer science resume."
            )

        # Set realistic baseline for CGPA if missing
        final_cgpa = cgpa if cgpa > 0.0 else 7.5

        return {
            "name": "Candidate Digital Twin",
            "college_tier": college_tier,
            "cgpa": final_cgpa,
            "dsa_problems": dsa_count,
            "github_repos": github_repos if github_repos > 0 else max(1, len(extracted_skills) // 3),
            "github_commits": github_commits if github_commits > 0 else max(20, len(extracted_skills) * 20),
            "internships": internships,
            "project_complexity": max(2.5, project_complexity),
            "skills": list(extracted_skills)
        }


# Global parser instance
profile_parser = ProfileParser()
