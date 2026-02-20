from collections import deque
from dataclasses import dataclass, field


@dataclass
class GraphState:
    nodes: dict[str, dict]
    edges: list[dict]
    adjacency: dict[str, list[str]]
    health_score: float


def build_graph(nodes: list[dict], edges: list[dict]) -> GraphState:
    nodes_by_id: dict[str, dict] = {n["id"]: n for n in nodes}

    adjacency: dict[str, list[str]] = {n["id"]: [] for n in nodes}
    for edge in edges:
        src = edge.get("source_node_id", "")
        tgt = edge.get("target_node_id", "")
        if src in adjacency:
            adjacency[src].append(tgt)
        else:
            adjacency[src] = [tgt]

    health = calculate_health(nodes)

    return GraphState(
        nodes=nodes_by_id,
        edges=edges,
        adjacency=adjacency,
        health_score=health,
    )


def bfs_downstream(graph: GraphState, start_node_id: str) -> list[str]:
    visited: set[str] = {start_node_id}
    queue: deque[str] = deque(graph.adjacency.get(start_node_id, []))
    result: list[str] = []

    for node_id in queue:
        visited.add(node_id)

    while queue:
        current = queue.popleft()
        result.append(current)
        for neighbor in graph.adjacency.get(current, []):
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)

    return result


def calculate_health(nodes: list[dict]) -> float:
    if not nodes:
        return 1.0
    fresh_count = sum(1 for n in nodes if n.get("status") == "fresh")
    return fresh_count / len(nodes)
