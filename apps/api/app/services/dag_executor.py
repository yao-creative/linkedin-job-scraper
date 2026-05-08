from __future__ import annotations

from collections import defaultdict, deque
from typing import Any


class DagExecutionError(Exception):
    pass


def topological_nodes(nodes: list[dict[str, Any]], edges: list[dict[str, Any]]) -> list[dict[str, Any]]:
    in_degree: dict[str, int] = {node["id"]: 0 for node in nodes}
    graph: dict[str, list[str]] = defaultdict(list)

    for edge in edges:
        graph[edge["source"]].append(edge["target"])
        in_degree[edge["target"]] += 1

    queue = deque(node_id for node_id, degree in in_degree.items() if degree == 0)
    ordered: list[str] = []
    while queue:
        node_id = queue.popleft()
        ordered.append(node_id)
        for target in graph[node_id]:
            in_degree[target] -= 1
            if in_degree[target] == 0:
                queue.append(target)

    if len(ordered) != len(nodes):
        raise DagExecutionError("DAG contains a cycle or disconnected dependency")

    node_map = {node["id"]: node for node in nodes}
    return [node_map[node_id] for node_id in ordered]


def execute_node(node: dict[str, Any], job_payload: dict[str, Any], previous_outputs: dict[str, dict[str, Any]]) -> dict[str, Any]:
    node_type = node["type"]
    description = job_payload["description_raw"].lower()

    if node_type == "extract_skills":
        skills = []
        for token in ("python", "fastapi", "postgresql", "react", "typescript", "kubernetes", "temporal"):
            if token in description:
                skills.append(token)
        return {"skills": sorted(set(skills))}

    if node_type == "salary_hints":
        return {"salary_hints": {"min": 120000, "max": 170000, "currency": "USD"}}

    if node_type == "company_metadata":
        return {
            "company_metadata": {
                "company_name": job_payload["company_name"],
                "location": job_payload["location"],
                "quality_signal": "high-growth",
            }
        }

    if node_type == "fit_score":
        skills = previous_outputs.get("extract-skills", {}).get("skills", [])
        score = min(100, 55 + len(skills) * 8)
        return {"fit_score": float(score), "summary": f"Matched {len(skills)} notable skills"}

    raise DagExecutionError(f"Unsupported node type: {node_type}")
