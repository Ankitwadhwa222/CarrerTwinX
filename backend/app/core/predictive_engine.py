"""Prototype placement/salary models trained at startup on generated synthetic labels."""
from typing import Dict, List, Any, Tuple
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.model_selection import train_test_split
from .knowledge_graph import ckg_engine
from .dataset_generator import dataset_generator

class PredictiveEngine:
    def __init__(self):
        self.clf_placement = None
        self.reg_salary = None
        self.feature_names: List[str] = []
        self.skills_list = [s["id"] for s in ckg_engine.get_all_skills()]
        self.is_trained = False
        self.train_models()

    def _prepare_features(self, df: pd.DataFrame) -> Tuple[np.ndarray, List[str]]:
        """Extracts numerical features and one-hot skill binary flags."""
        base_cols = [
            "college_tier", "cgpa", "dsa_problems", "github_repos",
            "github_commits", "internships", "project_complexity",
            "skill_count", "total_skill_points", "avg_skill_tier1_weight"
        ]
        skill_cols = [f"skill_{s}" for s in self.skills_list]
        feature_cols = base_cols + skill_cols
        return df[feature_cols].values, feature_cols

    def train_models(self, num_samples: int = 5000):
        """Generate synthetic data and train a classifier and salary regressor."""
        print("[PredictiveEngine] Generating training dataset...")
        df = dataset_generator.generate_dataset(num_samples=num_samples)
        X, self.feature_names = self._prepare_features(df)
        y_clf = df["is_tier1_placed"].values
        y_reg = df["salary_lpa"].values

        X_train, X_test, y_clf_train, y_clf_test, y_reg_train, y_reg_test = train_test_split(
            X, y_clf, y_reg, test_size=0.15, random_state=42
        )

        print("[PredictiveEngine] Training Gradient Boosting Placement Classifier...")
        self.clf_placement = HistGradientBoostingClassifier(
            max_iter=150, learning_rate=0.08, max_depth=6, random_state=42
        )
        self.clf_placement.fit(X_train, y_clf_train)

        print("[PredictiveEngine] Training Gradient Boosting Salary Regressor...")
        self.reg_salary = HistGradientBoostingRegressor(
            max_iter=150, learning_rate=0.08, max_depth=6, random_state=42
        )
        self.reg_salary.fit(X_train, y_reg_train)

        clf_acc = self.clf_placement.score(X_test, y_clf_test)
        reg_r2 = self.reg_salary.score(X_test, y_reg_test)
        print(f"[PredictiveEngine] Training Complete! Classifier Accuracy: {clf_acc:.3f}, Salary R2: {reg_r2:.3f}")
        self.is_trained = True

    def build_feature_vector(self, profile: Dict[str, Any]) -> np.ndarray:
        """Converts user profile dictionary into model feature vector."""
        college_tier = profile.get("college_tier", 2)
        cgpa = profile.get("cgpa", 7.5)
        dsa_problems = profile.get("dsa_problems", 100)
        github_repos = profile.get("github_repos", 4)
        github_commits = profile.get("github_commits", 150)
        internships = profile.get("internships", 0)
        project_complexity = profile.get("project_complexity", 4.0)

        skills = profile.get("skills", [])
        skill_count = len(skills)
        skill_weights = [ckg_engine.graph.nodes[s].get("tier1_weight", 0.5) for s in skills if s in ckg_engine.graph]
        total_skill_points = float(sum(skill_weights))
        avg_skill_tier1_weight = float(np.mean(skill_weights)) if skill_weights else 0.0

        base_values = [
            college_tier, cgpa, dsa_problems, github_repos,
            github_commits, internships, project_complexity,
            skill_count, total_skill_points, avg_skill_tier1_weight
        ]

        skill_values = [1 if s in skills else 0 for s in self.skills_list]
        return np.array(base_values + skill_values, dtype=float).reshape(1, -1)

    def predict(self, profile: Dict[str, Any]) -> Dict[str, Any]:
        """Return prototype model scores and heuristic role-match scores."""
        if not self.is_trained:
            self.train_models()

        X_vec = self.build_feature_vector(profile)

        # Predict Tier-1 Placement Probability (0-100%)
        prob_arr = self.clf_placement.predict_proba(X_vec)[0]
        tier1_prob = float(prob_arr[1])

        # Predict Expected Salary (LPA)
        pred_salary = float(self.reg_salary.predict(X_vec)[0])
        # Calculate realistic range bounds
        salary_min = max(3.5, round(pred_salary * 0.85, 1))
        salary_max = round(pred_salary * 1.25, 1)
        salary_expected = round(pred_salary, 1)

        # Calculate Track Suitabilities
        role_suitability = self._calculate_role_suitabilities(profile.get("skills", []), profile)

        return {
            "tier1_placement_probability": round(tier1_prob * 100, 1),
            "tier1_probability_raw": round(tier1_prob, 3),
            "salary_range": {
                "min_lpa": salary_min,
                "expected_lpa": salary_expected,
                "max_lpa": salary_max,
                "formatted": f"₹{salary_min} - ₹{salary_max} LPA"
            },
            "role_suitability": role_suitability
        }

    def _calculate_role_suitabilities(self, skills: List[str], profile: Dict[str, Any]) -> Dict[str, float]:
        """Compute rule-based role-match scores from skills, DSA count, and project score."""
        role_tracks = {
            "Backend Engineer": ["java", "spring_boot", "sql_relational", "redis_caching", "microservices", "system_design", "dsa_trees_graphs"],
            "Full-Stack Engineer": ["javascript", "typescript", "react", "nextjs", "nodejs_express", "sql_relational", "tailwind_ui"],
            "AI / ML Engineer": ["python", "numpy_pandas", "ml_basics", "deep_learning", "llms_genai", "mlops"],
            "DevOps / Cloud Specialist": ["linux_git", "docker", "kubernetes", "ci_cd_aws", "microservices", "system_design"]
        }

        user_skills_set = set(skills)
        suitability = {}

        for role, required in role_tracks.items():
            matched = len(user_skills_set.intersection(required))
            base_pct = (matched / len(required)) * 75.0
            # Add bonus for DSA & Projects
            dsa_bonus = min(15.0, (profile.get("dsa_problems", 0) / 300.0) * 15.0)
            proj_bonus = min(10.0, (profile.get("project_complexity", 4.0) / 10.0) * 10.0)
            score = round(min(98.0, base_pct + dsa_bonus + proj_bonus), 1)
            suitability[role] = score

        return suitability


# Global predictive engine instance
predictive_engine = PredictiveEngine()
