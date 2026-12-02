"""Generate procedural synthetic profiles and formula-labeled outcomes for prototyping."""
import numpy as np
import pandas as pd
from typing import Tuple, List
from .knowledge_graph import ckg_engine

class CareerDatasetGenerator:
    def __init__(self, seed: int = 42):
        np.random.seed(seed)
        self.skills_list = [s["id"] for s in ckg_engine.get_all_skills()]

    def generate_dataset(self, num_samples: int = 6000) -> pd.DataFrame:
        """Generates a rich, non-linear dataset of student profiles and placement outcomes."""
        data = []

        for i in range(num_samples):
            # Academic & Institution distribution
            college_tier = np.random.choice([1, 2, 3], p=[0.15, 0.35, 0.50])
            cgpa = np.clip(np.random.normal(loc=7.8 if college_tier == 1 else 7.4, scale=0.9), 5.5, 9.9)

            # DSA problem solving (Heavily correlates with Tier-1 placement)
            if college_tier == 1:
                dsa_problems = int(np.clip(np.random.exponential(scale=180), 10, 700))
            elif college_tier == 2:
                dsa_problems = int(np.clip(np.random.exponential(scale=120), 0, 600))
            else:
                dsa_problems = int(np.clip(np.random.exponential(scale=80), 0, 500))

            # GitHub & Open Source Footprint
            github_repos = int(np.clip(np.random.poisson(lam=4.5), 0, 25))
            github_commits = int(np.clip(github_repos * np.random.normal(loc=35, scale=20), 0, 1500))
            internships = int(np.clip(np.random.choice([0, 1, 2, 3], p=[0.45, 0.35, 0.15, 0.05]), 0, 3))
            project_complexity = np.clip(
                (github_repos * 0.4) + (internships * 1.5) + np.random.normal(3.0, 1.2),
                1.0, 10.0
            )

            # Assign skills realistically based on student effort / interest
            num_skills = int(np.clip(np.random.normal(loc=5.5, scale=2.5), 1, 15))
            assigned_skills = list(np.random.choice(self.skills_list, size=min(num_skills, len(self.skills_list)), replace=False))

            # Calculate Skill Domain Weights
            skill_weights = [ckg_engine.graph.nodes[s].get("tier1_weight", 0.5) for s in assigned_skills]
            avg_skill_tier1_weight = float(np.mean(skill_weights)) if skill_weights else 0.4
            total_skill_points = float(np.sum(skill_weights))

            # Synthetic label formula; this is not an observed causal relationship.
            # Base probability by tier
            tier_base = {1: 0.35, 2: 0.18, 3: 0.08}[college_tier]

            # DSA impact (Sigmoid response: 150+ is inflection point)
            dsa_factor = 1.0 / (1.0 + np.exp(-(dsa_problems - 180) / 60.0)) * 0.38

            # Skills & Projects impact
            skills_factor = np.clip((total_skill_points / 8.0) * 0.25, 0.0, 0.28)
            project_factor = np.clip((project_complexity / 10.0) * 0.15, 0.0, 0.18)
            internship_factor = internships * 0.07

            # CGPA gatekeeper (Penalty if CGPA < 7.0, bonus if > 8.5)
            cgpa_factor = 0.08 if cgpa >= 8.5 else (-0.12 if cgpa < 7.0 else 0.0)

            # Raw calculated probability
            calculated_prob = tier_base + dsa_factor + skills_factor + project_factor + internship_factor + cgpa_factor
            tier1_prob = float(np.clip(calculated_prob + np.random.normal(0, 0.03), 0.02, 0.98))

            # Outcome sampling
            is_tier1_placed = int(np.random.rand() < tier1_prob)

            # Salary LPA formulation
            if is_tier1_placed:
                base_salary = 12.0 + (dsa_problems * 0.025) + (total_skill_points * 0.8) + (project_complexity * 0.9)
                if college_tier == 1:
                    base_salary += 5.0
                salary_lpa = float(np.clip(base_salary + np.random.normal(0, 2.5), 10.0, 48.0))
            else:
                # Service / Tier-2/3 baseline
                base_salary = 3.6 + (cgpa * 0.3) + (total_skill_points * 0.3) + (internships * 0.8)
                salary_lpa = float(np.clip(base_salary + np.random.normal(0, 0.8), 3.0, 11.5))

            row = {
                "college_tier": college_tier,
                "cgpa": round(cgpa, 2),
                "dsa_problems": dsa_problems,
                "github_repos": github_repos,
                "github_commits": github_commits,
                "internships": internships,
                "project_complexity": round(project_complexity, 1),
                "skill_count": len(assigned_skills),
                "total_skill_points": round(total_skill_points, 2),
                "avg_skill_tier1_weight": round(avg_skill_tier1_weight, 2),
                "tier1_prob": round(tier1_prob, 3),
                "is_tier1_placed": is_tier1_placed,
                "salary_lpa": round(salary_lpa, 2),
                "skills_list": ",".join(assigned_skills)
            }

            # Add binary indicators for every skill
            for s in self.skills_list:
                row[f"skill_{s}"] = 1 if s in assigned_skills else 0

            data.append(row)

        df = pd.DataFrame(data)
        return df

# Global generator instance
dataset_generator = CareerDatasetGenerator()
