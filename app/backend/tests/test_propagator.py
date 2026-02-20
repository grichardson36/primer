"""Unit tests for app.backend.core.propagator.propagate_change."""

import pytest

from app.backend.core.graph import build_graph
from app.backend.core.propagator import propagate_change


# ---------------------------------------------------------------------------
# Helpers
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
# 1. Basic propagation — descending impact_weight order
# ---------------------------------------------------------------------------


def test_basic_propagation_order() -> None:
    """propagate_change returns downstream nodes ordered by descending
    impact_weight: B (0.8) before C (0.3)."""
    nodes = [_node("A"), _node("B"), _node("C")]
    edges = [_edge("A", "B", weight=0.8), _edge("A", "C", weight=0.3)]
    graph = build_graph(nodes, edges)

    result = propagate_change(graph, "A")

    assert len(result) == 2
    node_ids = [n["id"] for n in result]
    # B has higher impact_weight and must appear first
    assert node_ids[0] == "B"
    assert node_ids[1] == "C"


# ---------------------------------------------------------------------------
# 2. No downstream — leaf node returns []
# ---------------------------------------------------------------------------


def test_no_downstream_leaf() -> None:
    """propagate_change on a leaf node returns an empty list."""
    nodes = [_node("A"), _node("B")]
    edges = [_edge("A", "B")]
    graph = build_graph(nodes, edges)

    result = propagate_change(graph, "B")

    assert result == []


# ---------------------------------------------------------------------------
# 3. Multiple paths — A->B, A->C, B->D
# ---------------------------------------------------------------------------


def test_multiple_paths() -> None:
    """Propagating from A collects all reachable nodes: B, C, D."""
    nodes = [_node("A"), _node("B"), _node("C"), _node("D")]
    edges = [_edge("A", "B"), _edge("A", "C"), _edge("B", "D")]
    graph = build_graph(nodes, edges)

    result = propagate_change(graph, "A")
    result_ids = {n["id"] for n in result}

    assert result_ids == {"B", "C", "D"}
