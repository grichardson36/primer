"""Unit tests for app.backend.core.graph — build_graph, bfs_downstream,
calculate_health."""

import pytest

from app.backend.core.graph import GraphState, bfs_downstream, build_graph, calculate_health


# ---------------------------------------------------------------------------
# Helper builders
# ---------------------------------------------------------------------------


def _node(node_id: str, status: str = "fresh") -> dict:
    return {"id": node_id, "status": status, "driven_by": []}


def _edge(src: str, tgt: str, weight: float = 1.0) -> dict:
    return {
        "id": f"{src}->{tgt}",
        "source_node_id": src,
        "target_node_id": tgt,
        "edge_type": "drives",
        "confidence": 1.0,
        "impact_weight": weight,
    }


# ---------------------------------------------------------------------------
# 1. Empty graph
# ---------------------------------------------------------------------------


def test_empty_graph() -> None:
    """build_graph with no nodes/edges returns health 1.0 and empty dicts."""
    graph = build_graph([], [])

    assert graph.health_score == pytest.approx(1.0)
    assert graph.nodes == {}
    assert graph.adjacency == {}
    assert graph.edges == []


# ---------------------------------------------------------------------------
# 2. Single node
# ---------------------------------------------------------------------------


def test_single_node() -> None:
    """A graph with one fresh node has health 1.0."""
    graph = build_graph([_node("REQ-001")], [])

    assert graph.health_score == pytest.approx(1.0)
    assert "REQ-001" in graph.nodes


# ---------------------------------------------------------------------------
# 3. BFS downstream — linear chain A -> B -> C
# ---------------------------------------------------------------------------


def test_bfs_linear_chain() -> None:
    """bfs_downstream on A in A->B->C returns [B, C] in BFS order."""
    nodes = [_node("A"), _node("B"), _node("C")]
    edges = [_edge("A", "B"), _edge("B", "C")]
    graph = build_graph(nodes, edges)

    result = bfs_downstream(graph, "A")

    assert result == ["B", "C"]


# ---------------------------------------------------------------------------
# 4. BFS downstream — diamond: A->B, A->C, B->D, C->D
# ---------------------------------------------------------------------------


def test_bfs_diamond_graph() -> None:
    """Diamond graph: each downstream node appears exactly once."""
    nodes = [_node("A"), _node("B"), _node("C"), _node("D")]
    edges = [_edge("A", "B"), _edge("A", "C"), _edge("B", "D"), _edge("C", "D")]
    graph = build_graph(nodes, edges)

    result = bfs_downstream(graph, "A")

    assert set(result) == {"B", "C", "D"}
    # D must appear exactly once despite two paths leading to it
    assert result.count("D") == 1


# ---------------------------------------------------------------------------
# 5. BFS downstream — leaf node returns []
# ---------------------------------------------------------------------------


def test_bfs_leaf_node() -> None:
    """A leaf node (no outgoing edges) returns an empty list."""
    nodes = [_node("A"), _node("B")]
    edges = [_edge("A", "B")]
    graph = build_graph(nodes, edges)

    result = bfs_downstream(graph, "B")

    assert result == []


# ---------------------------------------------------------------------------
# 6. Health score — mixed statuses
# ---------------------------------------------------------------------------


def test_health_score_mixed() -> None:
    """2 fresh + 1 stale => health = 2/3."""
    nodes = [_node("A", "fresh"), _node("B", "fresh"), _node("C", "stale")]

    health = calculate_health(nodes)

    assert health == pytest.approx(2 / 3)


# ---------------------------------------------------------------------------
# 7. Health score — all stale
# ---------------------------------------------------------------------------


def test_health_score_all_stale() -> None:
    """All stale nodes => health = 0.0."""
    nodes = [_node("A", "stale"), _node("B", "stale")]

    health = calculate_health(nodes)

    assert health == pytest.approx(0.0)


# ---------------------------------------------------------------------------
# 8. Circular graph safety
# ---------------------------------------------------------------------------


def test_bfs_circular_graph() -> None:
    """A->B->A: bfs_downstream must terminate and not infinite-loop."""
    nodes = [_node("A"), _node("B")]
    edges = [_edge("A", "B"), _edge("B", "A")]
    graph = build_graph(nodes, edges)

    # Must not hang; result should not contain A (the start node)
    result = bfs_downstream(graph, "A")

    assert "A" not in result
    assert "B" in result
