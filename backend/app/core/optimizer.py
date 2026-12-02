"""Build a prerequisite-aware learning plan within a user-provided hour budget."""
import json
from typing import Any

import networkx as nx

from .auth import get_db
from .knowledge_graph import ckg_engine


class RoleRequirementsNotFoundError(ValueError):
    pass


class ConstrainedPathOptimizer:
    def get_role_target_skills(self, target_role_name_or_id: str) -> list[str]:
        conn = get_db()
        try:
            row = conn.execute(
                """
                SELECT required_skills_json FROM career_roles
                WHERE id = ? OR title = ? OR title LIKE ?
                """,
                (
                    target_role_name_or_id,
                    target_role_name_or_id,
                    f"%{target_role_name_or_id}%",
                ),
            ).fetchone()
        finally:
            conn.close()

        if not row or not row["required_skills_json"]:
            raise RoleRequirementsNotFoundError(
                f"No skill requirements are configured for role '{target_role_name_or_id}'."
            )
        return json.loads(row["required_skills_json"])

    def optimize_roadmap(
        self,
        profile: dict[str, Any],
        target_role: str = "Backend Systems Engineer",
        timeline_months: int = 4,
        daily_hours: float = 2.5,
        completed_milestone_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        total_budget = int(timeline_months * 30 * daily_hours)
        profile_skills = set(profile.get("skills", []))
        reported_skills = set(completed_milestone_ids or [])
        completed_skills = profile_skills | reported_skills
        target_skills = set(self.get_role_target_skills(target_role))
        missing_targets = target_skills - completed_skills

        required_nodes = set()
        for skill_id in missing_targets:
            if skill_id not in ckg_engine.graph:
                continue
            required_nodes.add(skill_id)
            required_nodes.update(
                ancestor
                for ancestor in ckg_engine.get_all_ancestors(skill_id)
                if ancestor not in completed_skills
            )

        subgraph = ckg_engine.graph.subgraph(required_nodes)
        try:
            ordered_skills = list(nx.topological_sort(subgraph))
        except nx.NetworkXUnfeasible:
            ordered_skills = sorted(required_nodes)

        milestones = []
        hours_used = 0
        scheduled_skills = set(completed_skills)
        for skill_id in ordered_skills:
            skill = ckg_engine.graph.nodes[skill_id]
            effort_hours = max(0, int(skill.get("hours", 0)))
            if hours_used + effort_hours > total_budget:
                continue
            prerequisites = ckg_engine.get_prerequisites(skill_id)
            if not set(prerequisites).issubset(scheduled_skills):
                continue

            hours_used += effort_hours
            scheduled_skills.add(skill_id)
            milestones.append(
                {
                    "milestone_id": skill_id,
                    "title": skill.get("label", skill_id),
                    "category": skill.get("category", "General"),
                    "hours": effort_hours,
                    "cumulative_hours": hours_used,
                    "prerequisites": prerequisites,
                    "resources": skill.get("resources", []),
                    "type": "skill",
                }
            )

        phases = self._partition_into_phases(milestones, timeline_months)
        return {
            "target_role": target_role,
            "constraints": {
                "timeline_months": timeline_months,
                "daily_hours": daily_hours,
                "total_budget_hours": total_budget,
                "hours_utilized": hours_used,
                "utilization_pct": round(hours_used / total_budget * 100, 1)
                if total_budget
                else 0,
            },
            "target_skill_count": len(target_skills),
            "completed_skill_count": len(target_skills & completed_skills),
            "remaining_skill_count": len(missing_targets),
            "milestone_count": len(milestones),
            "milestones": milestones,
            "phases": phases,
        }

    @staticmethod
    def _partition_into_phases(
        milestones: list[dict[str, Any]], num_months: int
    ) -> list[dict[str, Any]]:
        if not milestones:
            return []

        phase_count = max(1, min(num_months, len(milestones)))
        phase_size = (len(milestones) + phase_count - 1) // phase_count
        phases = []
        for offset in range(0, len(milestones), phase_size):
            phase_number = len(phases) + 1
            phase_milestones = milestones[offset:offset + phase_size]
            phases.append(
                {
                    "phase_number": phase_number,
                    "phase_title": f"Phase {phase_number}: Skill development",
                    "hours_budget": sum(item["hours"] for item in phase_milestones),
                    "milestones": phase_milestones,
                }
            )
        return phases


path_optimizer = ConstrainedPathOptimizer()
