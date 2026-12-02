"""Manual smoke checks for CareerTwinX backend modules."""
import sys
import os

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

from app.core.knowledge_graph import ckg_engine
from app.core.optimizer import path_optimizer
from app.core.profile_parser import profile_parser

def test_all():
    print("\n--- 1. Testing Career Knowledge Graph (CKG) ---")
    skills = ckg_engine.get_all_skills()
    edges = ckg_engine.get_all_edges()
    print(f"Total Skills: {len(skills)}, Total Edges: {len(edges)}")
    assert len(skills) >= 20, "Expected at least 20 skills"
    assert len(edges) >= 15, "Expected at least 15 edges"

    prereqs = ckg_engine.get_prerequisites("kubernetes")
    print(f"Prerequisites for Kubernetes: {prereqs}")
    assert "docker" in prereqs, "Docker should be prerequisite for Kubernetes"

    test_profile = {
        "college_tier": 3,
        "cgpa": 7.8,
        "dsa_problems": 220,
        "github_repos": 5,
        "github_commits": 200,
        "internships": 1,
        "project_complexity": 6.0,
        "skills": ["java", "spring_boot", "sql_relational", "dsa_basics", "dsa_trees_graphs", "docker"]
    }
    print("\n--- 2. Testing Constrained Path Optimizer ---")
    roadmap = path_optimizer.optimize_roadmap(
        profile=test_profile,
        target_role="Backend Systems Engineer",
        timeline_months=3,
        daily_hours=2.0
    )
    print(
        f"Skill coverage: {roadmap['completed_skill_count']}/"
        f"{roadmap['target_skill_count']}; "
        f"planned hours: {roadmap['constraints']['hours_utilized']}"
    )
    print(f"Generated {len(roadmap['milestones'])} Milestones across {len(roadmap['phases'])} phases")
    for m in roadmap['milestones'][:3]:
        print(f"  -> [{m['hours']} hrs] {m['title']}")

    print("\n--- 3. Testing Profile Text Parser ---")
    sample_resume = """
    John Doe
    B.Tech Computer Science (CGPA: 8.5)
    Solved 300+ problems on LeetCode. Completed 1 Internship at XYZ Tech.
    Technical Skills: Java, Spring Boot, PostgreSQL, Docker, Redis, Kubernetes, React, Python.
    Built microservices e-commerce platform and deployed on AWS.
    """
    parsed = profile_parser.parse_text_profile(sample_resume)
    print(f"Parsed Skills: {parsed['skills']}")
    print(f"Parsed CGPA: {parsed['cgpa']}, DSA: {parsed['dsa_problems']}, Internships: {parsed['internships']}")
    assert "java" in parsed["skills"]
    assert "spring_boot" in parsed["skills"]
    assert parsed["dsa_problems"] >= 200

    print("\n" + "=" * 50)
    print("✅ BACKEND PROTOTYPE MODULE SMOKE CHECKS PASSED!")
    print("=" * 50)

if __name__ == "__main__":
    test_all()
