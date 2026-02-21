"""
DOT pipeline linter and validator.
Returns a list of warning/error strings for a parsed Pipeline.
"""
from __future__ import annotations

from attractor.pipeline.dot_parser import Pipeline


def lint(pipeline: Pipeline) -> list[str]:
    """Validate a pipeline and return a list of lint issues.

    Issues are prefixed with "ERROR:" or "WARNING:" for severity filtering.

    Args:
        pipeline: A parsed Pipeline object.

    Returns:
        List of issue strings. Empty list means no issues.
    """
    issues: list[str] = []

    if not pipeline.nodes:
        issues.append("ERROR: Pipeline has no nodes.")
        return issues

    # Check for start node
    start_nodes = [n for n in pipeline.nodes.values() if n.type == "start"]
    if not start_nodes:
        issues.append(
            "WARNING: No node with type=start found. "
            "The engine will use the first node with no incoming edges."
        )
    elif len(start_nodes) > 1:
        ids = [n.id for n in start_nodes]
        issues.append(f"ERROR: Multiple start nodes found: {ids}. Only one is allowed.")

    # Check for end node
    end_nodes = [n for n in pipeline.nodes.values() if n.type == "end"]
    if not end_nodes:
        issues.append(
            "WARNING: No node with type=end found. "
            "The pipeline will terminate when it reaches a node with no outgoing edges."
        )
    elif len(end_nodes) > 3:
        ids = [n.id for n in end_nodes]
        issues.append(f"WARNING: {len(end_nodes)} end nodes found: {ids}.")

    # Check edge references
    for edge in pipeline.edges:
        if edge.source not in pipeline.nodes:
            issues.append(
                f"ERROR: Edge source '{edge.source}' is not defined as a node."
            )
        if edge.target not in pipeline.nodes:
            issues.append(
                f"ERROR: Edge target '{edge.target}' is not defined as a node."
            )

    # Check for unreachable nodes (reachability from start)
    start = pipeline.start_node()
    if start:
        reachable: set[str] = set()
        queue = [start.id]
        while queue:
            nid = queue.pop(0)
            if nid in reachable:
                continue
            reachable.add(nid)
            for edge in pipeline.successors(nid):
                if edge.target in pipeline.nodes:
                    queue.append(edge.target)

        unreachable = set(pipeline.nodes.keys()) - reachable
        for nid in sorted(unreachable):
            issues.append(f"WARNING: Node '{nid}' is unreachable from the start node.")

    # Check LLM nodes have prompts
    for node in pipeline.nodes.values():
        if node.type == "llm" and not node.prompt:
            issues.append(
                f"WARNING: LLM node '{node.id}' has no prompt attribute. "
                f"It will produce empty output."
            )

    # Check branch nodes have condition
    for node in pipeline.nodes.values():
        if node.type == "branch":
            succs = pipeline.successors(node.id)
            if len(succs) <= 1:
                issues.append(
                    f"WARNING: Branch node '{node.id}' has only {len(succs)} outgoing edge(s). "
                    f"A branch node should have multiple outgoing edges with conditions."
                )

    # Check for self-loops without conditions (infinite loop risk)
    for edge in pipeline.edges:
        if edge.source == edge.target:
            issues.append(
                f"WARNING: Node '{edge.source}' has a self-loop edge. "
                f"This may cause an infinite loop."
            )

    # Check for potential dead ends (non-end nodes with no successors)
    for node in pipeline.nodes.values():
        if node.type in ("end", "start"):
            continue
        succs = pipeline.successors(node.id)
        if not succs:
            issues.append(
                f"WARNING: Node '{node.id}' (type={node.type!r}) has no outgoing edges. "
                f"The pipeline will terminate here. Consider adding an edge to an end node."
            )

    return issues
