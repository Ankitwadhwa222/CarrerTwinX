"""One-feature-at-a-time sensitivity checks and model what-if comparisons."""
from typing import Dict, List, Any
import numpy as np
from .predictive_engine import predictive_engine
from .knowledge_graph import ckg_engine


def _comparison_note(score_difference: float) -> str:
    direction = "higher" if score_difference >= 0 else "lower"
    return (
        f"The model score is {abs(score_difference):.1f} points {direction} "
        "than in this comparison scenario."
    )


class ExplainabilityEngine:
    def __init__(self):
        self.engine = predictive_engine

    def explain_profile(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        """Compare model scores with selected profile inputs changed individually."""
        baseline_profile = {
            "college_tier": 2,
            "cgpa": 7.0,
            "dsa_problems": 50,
            "github_repos": 1,
            "github_commits": 30,
            "internships": 0,
            "project_complexity": 3.0,
            "skills": []
        }

        # Compare the current model score
        current_res = self.engine.predict(profile)
        current_score = current_res["tier1_placement_probability"]

        # Compare with a generic baseline profile.
        base_res = self.engine.predict(baseline_profile)
        base_score = base_res["tier1_placement_probability"]

        sensitivities = []

        # 1. DSA Contribution
        dsa = profile.get("dsa_problems", 0)
        dsa_variant = dict(profile, dsa_problems=50)
        dsa_diff = round(current_score - self.engine.predict(dsa_variant)["tier1_placement_probability"], 1)
        sensitivities.append({
            "feature": "DSA Proficiency",
            "value": f"{dsa} problems solved",
            "score_delta_points": dsa_diff,
            "direction": "positive" if dsa_diff >= 0 else "negative",
            "category": "Algorithmic Skills",
            "insight": _comparison_note(dsa_diff)
        })

        # 2. CGPA & Academic Standing
        cgpa = profile.get("cgpa", 7.5)
        cgpa_variant = dict(profile, cgpa=7.0)
        cgpa_diff = round(current_score - self.engine.predict(cgpa_variant)["tier1_placement_probability"], 1)
        sensitivities.append({
            "feature": "Academic CGPA",
            "value": f"{cgpa} / 10.0",
            "score_delta_points": cgpa_diff,
            "direction": "positive" if cgpa_diff >= 0 else "negative",
            "category": "Academics",
            "insight": _comparison_note(cgpa_diff)
        })

        # 3. College Tier Factor
        tier = profile.get("college_tier", 2)
        tier_labels = {1: "Tier-1 (IIT/NIT/BITS)", 2: "Tier-2 (State/Premier Private)", 3: "Tier-3 (Affiliated/Regional)"}
        tier_variant = dict(profile, college_tier=2)
        tier_diff = round(current_score - self.engine.predict(tier_variant)["tier1_placement_probability"], 1)
        sensitivities.append({
            "feature": "College Tier Baseline",
            "value": tier_labels.get(tier, "Tier-2"),
            "score_delta_points": tier_diff,
            "direction": "positive" if tier_diff >= 0 else "negative",
            "category": "Institutional Advantage",
            "insight": _comparison_note(tier_diff)
        })

        # 4. Internships Impact
        internships = profile.get("internships", 0)
        intern_variant = dict(profile, internships=0)
        intern_diff = round(current_score - self.engine.predict(intern_variant)["tier1_placement_probability"], 1)
        sensitivities.append({
            "feature": "Industry Experience",
            "value": f"{internships} Internships",
            "score_delta_points": intern_diff,
            "direction": "positive" if intern_diff >= 0 else "negative",
            "category": "Experience",
            "insight": _comparison_note(intern_diff)
        })

        # 5. Project & Open Source Complexity
        proj_score = profile.get("project_complexity", 4.0)
        repos = profile.get("github_repos", 2)
        proj_variant = dict(profile, project_complexity=3.0, github_repos=1)
        proj_diff = round(current_score - self.engine.predict(proj_variant)["tier1_placement_probability"], 1)
        sensitivities.append({
            "feature": "Project Depth & GitHub",
            "value": f"{repos} Repos (Score {proj_score}/10)",
            "score_delta_points": proj_diff,
            "direction": "positive" if proj_diff >= 0 else "negative",
            "category": "Practical Engineering",
            "insight": _comparison_note(proj_diff)
        })

        # 6. Skill Tree High-Impact Attributions
        skills = profile.get("skills", [])
        sensitive_skills = []
        for s in skills:
            if s in ckg_engine.graph:
                skill_variant = dict(profile, skills=[x for x in skills if x != s])
                s_diff = round(current_score - self.engine.predict(skill_variant)["tier1_placement_probability"], 1)
                if abs(s_diff) > 0.4:
                    sensitive_skills.append({
                        "skill_id": s,
                        "skill_name": ckg_engine.graph.nodes[s].get("label", s),
                        "score_delta_points": s_diff
                    })

        sensitive_skills.sort(key=lambda x: x["score_delta_points"], reverse=True)

        what_if_scenarios = self._generate_what_if_scenarios(profile, current_score)

        return {
            "model_score": current_score,
            "base_reference_model_score": base_score,
            "input_sensitivities": sensitivities,
            "sensitive_skills": sensitive_skills[:5],
            "what_if_scenarios": what_if_scenarios
        }

    def _generate_what_if_scenarios(self, profile: Dict[str, Any], current_score: float) -> List[Dict[str, Any]]:
        """Compare single-input what-if scores, using rough effort estimates."""
        candidates = []

        # Scenario 1: +100 DSA problems
        dsa_current = profile.get("dsa_problems", 100)
        p_dsa = dict(profile, dsa_problems=dsa_current + 100)
        gain_dsa = round(self.engine.predict(p_dsa)["tier1_placement_probability"] - current_score, 1)
        if gain_dsa > 0:
            candidates.append({
                "action": f"Solve +100 additional DSA problems (Target: {dsa_current + 100})",
                "model_score_delta_points": gain_dsa,
                "effort_hours": 70,
                "score_gain_per_hour": round(gain_dsa / 70.0, 2)
            })

        # Scenario 2: Complete 1 Industry Internship
        interns_current = profile.get("internships", 0)
        p_intern = dict(profile, internships=interns_current + 1)
        gain_intern = round(self.engine.predict(p_intern)["tier1_placement_probability"] - current_score, 1)
        if gain_intern > 0:
            candidates.append({
                "action": "Complete 1 additional internship",
                "model_score_delta_points": gain_intern,
                "effort_hours": 160,
                "score_gain_per_hour": round(gain_intern / 160.0, 2)
            })

        # Scenario 3: Learn eligible next skills
        current_skills = profile.get("skills", [])
        eligible = ckg_engine.get_eligible_next_skills(current_skills)
        for s in eligible[:4]:
            p_skill = dict(profile, skills=current_skills + [s["id"]])
            gain_s = round(self.engine.predict(p_skill)["tier1_placement_probability"] - current_score, 1)
            if gain_s > 0:
                hours = s.get("hours", 40)
                candidates.append({
                    "action": f"Master {s['label']}",
                    "model_score_delta_points": gain_s,
                    "effort_hours": hours,
                    "score_gain_per_hour": round(gain_s / float(hours), 2)
                })

        candidates.sort(key=lambda x: x["model_score_delta_points"], reverse=True)
        return candidates[:4]


# Global explainability instance
explainability_engine = ExplainabilityEngine()
