"""
Career Knowledge Graph (CKG) Engine
Synchronizes with PostgreSQL, maintains a live Directed Acyclic Graph (DAG),
and provides dynamic skill search, prerequisite resolution, and graph mutations.
"""
from typing import Dict, List, Set, Any, Optional
import networkx as nx
import json
import time
from .auth import get_db, init_db
from .learning_resources import catalog_skill_resources

class CareerKnowledgeGraph:
    def __init__(self):
        self.graph = nx.DiGraph()
        init_db()
        self.reload_from_db()

    def reload_from_db(self):
        """Loads all skills and dependencies from PostgreSQL into the NetworkX DAG."""
        self.graph.clear()
        conn = get_db()

        # Load Skill Nodes
        skills = conn.execute("SELECT * FROM skills").fetchall()
        for s in skills:
            resources = json.loads(s["resources_json"]) if s["resources_json"] else []
            self.graph.add_node(
                s["id"],
                id=s["id"],
                label=s["label"],
                category=s["category"],
                difficulty=s["difficulty"],
                hours=s["hours"],
                demand=s["demand"],
                tier1_weight=s["tier1_weight"],
                description=s["description"] or "",
                resources=resources,
                created_at=s["created_at"]
            )

        # Load Prerequisite Edges
        deps = conn.execute("SELECT source, target FROM skill_dependencies").fetchall()
        for d in deps:
            if d["source"] in self.graph and d["target"] in self.graph:
                self.graph.add_edge(d["source"], d["target"])

        conn.close()

    def get_all_skills(self) -> List[Dict[str, Any]]:
        """Returns all skill nodes with full metadata."""
        return [
            {"id": n, **self.graph.nodes[n]}
            for n in self.graph.nodes
        ]

    def get_all_edges(self) -> List[Dict[str, str]]:
        """Returns all prerequisite dependency edges."""
        return [{"source": u, "target": v} for u, v in self.graph.edges]

    def get_prerequisites(self, skill_id: str) -> List[str]:
        """Returns direct prerequisites for a given skill."""
        if skill_id in self.graph:
            return list(self.graph.predecessors(skill_id))
        return []

    def get_all_ancestors(self, skill_id: str) -> Set[str]:
        """Returns all transitive prerequisites needed before learning this skill."""
        if skill_id in self.graph:
            return nx.ancestors(self.graph, skill_id)
        return set()

    def get_eligible_next_skills(self, acquired_skills: List[str]) -> List[Dict[str, Any]]:
        """Determines skills whose prerequisites are fully satisfied by acquired_skills."""
        acquired_set = set(acquired_skills)
        eligible = []

        for node in self.graph.nodes:
            if node not in acquired_set:
                prereqs = set(self.graph.predecessors(node))
                if prereqs.issubset(acquired_set):
                    eligible.append({"id": node, **self.graph.nodes[node]})

        eligible.sort(key=lambda x: x["demand"] * x["tier1_weight"], reverse=True)
        return eligible

    def calculate_domain_coverage(self, acquired_skills: List[str]) -> Dict[str, float]:
        """Computes coverage percentage across dynamic categories present in the graph."""
        coverage = {}
        cat_totals = {}
        cat_acquired = {}

        for n, data in self.graph.nodes(data=True):
            cat = data.get("category", "Other")
            cat_totals[cat] = cat_totals.get(cat, 0) + 1
            if n in acquired_skills:
                cat_acquired[cat] = cat_acquired.get(cat, 0) + 1

        for cat, total in cat_totals.items():
            acq = cat_acquired.get(cat, 0)
            coverage[cat] = round((acq / total) * 100, 1)

        return coverage

    def search_skills(self, query: str) -> List[Dict[str, Any]]:
        """Dynamically searches skills across label, category, and description."""
        q = query.lower().strip()
        if not q:
            return self.get_all_skills()

        matches = []
        for n, data in self.graph.nodes(data=True):
            if (q in data.get("label", "").lower() or 
                q in data.get("category", "").lower() or 
                q in data.get("description", "").lower() or 
                q in n.lower()):
                matches.append({"id": n, **data})
        return matches

    def add_custom_skill(
        self,
        skill_id: str,
        label: str,
        category: str,
        difficulty: int = 2,
        hours: int = 35,
        demand: float = 0.85,
        tier1_weight: float = 0.80,
        description: str = "",
        prerequisites: Optional[List[str]] = None,
        resources: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """Inserts a new skill into PostgreSQL and updates the live DAG."""
        s_id = skill_id.lower().strip().replace(" ", "_").replace("-", "_")
        if not s_id or not label:
            raise ValueError("Skill ID and label are required.")

        conn = get_db()
        cur_time = time.time()
        res_json = json.dumps(resources or [])

        with conn:
            conn.execute("""
                INSERT INTO skills 
                (id, label, category, difficulty, hours, demand, tier1_weight, description, resources_json, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    label = EXCLUDED.label,
                    category = EXCLUDED.category,
                    difficulty = EXCLUDED.difficulty,
                    hours = EXCLUDED.hours,
                    demand = EXCLUDED.demand,
                    tier1_weight = EXCLUDED.tier1_weight,
                    description = EXCLUDED.description,
                    resources_json = EXCLUDED.resources_json,
                    created_at = EXCLUDED.created_at
            """, (s_id, label.strip(), category.strip(), difficulty, hours, demand, tier1_weight, description.strip(), res_json, cur_time))

            if prerequisites:
                for p in prerequisites:
                    p_id = p.strip()
                    if p_id:
                        conn.execute("INSERT INTO skill_dependencies (source, target) VALUES (%s, %s) ON CONFLICT (source, target) DO NOTHING", (p_id, s_id))
            catalog_skill_resources(
                conn,
                skill_id=s_id,
                resources_json=res_json,
                catalog_origin="user_supplied_skill",
            )

        conn.close()
        self.reload_from_db()
        return {"id": s_id, **self.graph.nodes.get(s_id, {})}


# Global instance
ckg_engine = CareerKnowledgeGraph()
