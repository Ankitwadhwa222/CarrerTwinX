"""Manual smoke checks for the prototype's database-backed features."""
import sys
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

from app.core.knowledge_graph import ckg_engine
from app.core.market_analytics import market_analytics
from app.core.optimizer import path_optimizer

def test_dynamic_saas():
    print("--- 1. Testing PostgreSQL-Backed Knowledge Graph ---")
    skills = ckg_engine.get_all_skills()
    print(f"Total Database Skills Loaded: {len(skills)}")
    assert len(skills) >= 28

    print("\n--- 2. Testing Dynamic Skill Search ---")
    rust_matches = ckg_engine.search_skills("rust")
    print(f"Found {len(rust_matches)} match(es) for 'rust': {[m['label'] for m in rust_matches]}")
    assert len(rust_matches) > 0

    print("\n--- 3. Testing Dynamic Custom Skill Injection ---")
    new_skill = ckg_engine.add_custom_skill(
        skill_id="apache_flink",
        label="Apache Flink Stream Processing",
        category="Backend",
        difficulty=4,
        hours=45,
        demand=0.89,
        tier1_weight=0.92,
        description="Stateful stream processing, event time semantics, and distributed stream joins.",
        prerequisites=["java", "kafka_queues"],
        resources=[{"title": "Apache Flink Documentation", "url": "https://flink.apache.org", "type": "docs"}]
    )
    print(f"Injected Custom Skill: {new_skill['label']} (Prereqs: {ckg_engine.get_prerequisites('apache_flink')})")
    assert "kafka_queues" in ckg_engine.get_prerequisites("apache_flink")

    print("\n--- 4. Testing Seeded Market Analytics & Illustrative Salary Curve ---")
    market = market_analytics.get_market_intelligence()
    print(f"Tracked Postings: {market['macro_metrics']['total_tracked_postings']}")
    print(f"Trending Skills Count: {len(market['trending_skills'])}")
    print(f"Salary Distribution Points: {len(market['salary_distribution_curve'])}")
    assert len(market['salary_distribution_curve']) > 15
    assert len(market['trending_skills']) > 0

    print("\n--- 5. Testing Heuristic Roadmap with Seeded Resource Links ---")
    sample_profile = {
        "college_tier": 3,
        "cgpa": 7.5,
        "dsa_problems": 100,
        "github_repos": 3,
        "github_commits": 100,
        "internships": 0,
        "project_complexity": 4.0,
        "skills": ["java", "dsa_basics"]
    }
    roadmap = path_optimizer.optimize_roadmap(
        profile=sample_profile,
        target_role="Backend Systems Engineer",
        timeline_months=4,
        daily_hours=2.5
    )
    print(f"Optimized Roadmap Milestones: {len(roadmap['milestones'])}")
    first_milestone = roadmap['milestones'][0]
    print(f"First Scheduled Milestone: {first_milestone['title']}")
    print(f"Attached Resources: {first_milestone.get('resources', [])}")
    assert len(roadmap['milestones']) > 0

    print("\n" + "=" * 60)
    print("✅ PROTOTYPE DATABASE-BACKED FEATURE SMOKE CHECKS PASSED!")
    print("=" * 60)

if __name__ == "__main__":
    test_dynamic_saas()
