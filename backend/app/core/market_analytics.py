"""Read seeded market/role rows and generate an illustrative salary curve."""
from typing import Dict, List, Any
import numpy as np
import json
from .auth import get_db

class MarketAnalyticsEngine:
    def __init__(self):
        pass

    def get_market_intelligence(self) -> Dict[str, Any]:
        """Return stored market fields and a generated illustrative salary curve."""
        conn = get_db()

        # 1. Fetch Dynamic Roles
        roles_rows = conn.execute("SELECT * FROM career_roles").fetchall()
        roles_data = []
        for r in roles_rows:
            skills = json.loads(r["required_skills_json"]) if r["required_skills_json"] else []
            roles_data.append({
                "id": r["id"],
                "title": r["title"],
                "category": r["category"],
                "base_salary_min": r["base_salary_min"],
                "base_salary_max": r["base_salary_max"],
                "expected_salary": round((r["base_salary_min"] + r["base_salary_max"]) / 2.0, 1),
                "skills_count": len(skills),
                "description": r["description"]
            })

        # 2. Fetch Skill Trends
        trends_rows = conn.execute("""
            SELECT m.*, s.label, s.category, s.demand, s.tier1_weight
            FROM market_trends m
            JOIN skills s ON m.skill_id = s.id
            ORDER BY m.growth_rate DESC
        """).fetchall()

        trends_data = []
        for t in trends_rows:
            companies = json.loads(t["top_companies_json"]) if t["top_companies_json"] else []
            trends_data.append({
                "skill_id": t["skill_id"],
                "label": t["label"],
                "category": t["category"],
                "growth_rate_pct": t["growth_rate"],
                "avg_salary_lpa": t["avg_salary_lpa"],
                "postings_count": t["postings_count"],
                "top_companies": companies,
                "tier1_weight": t["tier1_weight"]
            })

        conn.close()

        # 3. Generate an illustrative salary curve; it is not fitted to observed data.
        salary_curve = self._generate_salary_distribution_curve(roles_data)

        return {
            "status": "success",
            "roles_overview": roles_data,
            "trending_skills": trends_data,
            "salary_distribution_curve": salary_curve,
            "macro_metrics": {
                "total_tracked_postings": sum(t["postings_count"] for t in trends_data),
                "average_industry_ctc": round(float(np.mean([t["avg_salary_lpa"] for t in trends_data])) if trends_data else 16.5, 1),
                "highest_growth_domain": "AI / GenAI Engineering (+44.5%)",
                "top_in_demand_skill": trends_data[0]["label"] if trends_data else "LLMs, RAG & GenAI Engineering"
            }
        }

    def _generate_salary_distribution_curve(self, roles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate multi-modal salary density points from fixed illustrative assumptions."""
        points = []
        x_values = np.linspace(3, 48, 24)

        # Multi-modal Gaussian mixture representation (Tier 3 base + Tier 2 median + Tier 1 peak)
        mu1, s1 = 6.5, 2.0   # Entry / Service
        mu2, s2 = 16.0, 4.5  # Mid Tier-2 / Product
        mu3, s3 = 28.0, 6.0  # Top Tier-1 / MNC

        for x in x_values:
            val1 = (1.0 / (s1 * np.sqrt(2 * np.pi))) * np.exp(-0.5 * ((x - mu1) / s1) ** 2) * 0.45
            val2 = (1.0 / (s2 * np.sqrt(2 * np.pi))) * np.exp(-0.5 * ((x - mu2) / s2) ** 2) * 0.40
            val3 = (1.0 / (s3 * np.sqrt(2 * np.pi))) * np.exp(-0.5 * ((x - mu3) / s3) ** 2) * 0.15
            density = (val1 + val2 + val3) * 100

            points.append({
                "salary_lpa": round(float(x), 1),
                "density": round(float(density), 2),
                "tier3_density": round(float(val1 * 100), 2),
                "tier1_product_density": round(float((val2 + val3) * 100), 2)
            })

        return points


# Global market analytics instance
market_analytics = MarketAnalyticsEngine()
