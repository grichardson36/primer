from app.backend.core.graph import GraphState, bfs_downstream


def propagate_change(graph: GraphState, changed_node_id: str) -> list[dict]:
    downstream_ids = bfs_downstream(graph, changed_node_id)

    # Build a map from node_id → max incoming impact_weight from upstream edges
    max_impact: dict[str, float] = {}
    for edge in graph.edges:
        tgt = edge.get("target_node_id", "")
        weight = float(edge.get("impact_weight", 0.0))
        if tgt in max_impact:
            max_impact[tgt] = max(max_impact[tgt], weight)
        else:
            max_impact[tgt] = weight

    downstream_nodes: list[dict] = []
    for node_id in downstream_ids:
        node = graph.nodes.get(node_id)
        if node is not None:
            downstream_nodes.append(node)

    downstream_nodes.sort(
        key=lambda n: max_impact.get(n["id"], 0.0),
        reverse=True,
    )

    return downstream_nodes
