"""
Attractor pipeline execution engine.
Traverses a Pipeline graph from start to end, executing node handlers
and resolving conditional edges based on context.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from attractor.pipeline.dot_parser import DOTParser, Pipeline, PipelineEdge, PipelineNode
from attractor.pipeline.state import NodeExecution, PipelineState
from attractor.pipeline.nodes import BUILTIN_HANDLERS, interpolate


@dataclass
class PipelineResult:
    """Result of a completed pipeline execution."""

    pipeline_name: str
    status: str  # "completed" or "failed"
    context: dict[str, Any] = field(default_factory=dict)
    executions: list[NodeExecution] = field(default_factory=list)
    error: str | None = None
    duration_ms: int = 0

    @property
    def success(self) -> bool:
        return self.status == "completed"

    @property
    def output(self) -> str | None:
        """Convenience accessor for the final output value."""
        return self.context.get("last_output")


class PipelineEngine:
    """Executes Attractor pipelines defined in Graphviz DOT format.

    Usage:
        engine = PipelineEngine()
        result = engine.run("pipeline.dot", initial_context={"name": "Alice"})
        print(result.output)
    """

    def __init__(
        self,
        llm_client=None,
        default_model: str = "claude-sonnet-4-6",
        default_provider: str | None = None,
        custom_handlers: dict | None = None,
    ) -> None:
        from attractor.llm.client import Client
        self.llm_client = llm_client or Client.from_env()
        self.default_model = default_model
        self.default_provider = default_provider
        self._handlers: dict = {**BUILTIN_HANDLERS, **(custom_handlers or {})}

    def register_handler(self, node_type: str, handler) -> None:
        """Register a custom node handler for a given node type."""
        self._handlers[node_type] = handler

    def run(
        self,
        pipeline: Pipeline | str,
        initial_context: dict[str, Any] | None = None,
    ) -> PipelineResult:
        """Execute a pipeline from start to end.

        Args:
            pipeline: A Pipeline object or path to a .dot file.
            initial_context: Initial context variables available to all nodes.

        Returns:
            PipelineResult with final status, context, and execution records.
        """
        if isinstance(pipeline, str):
            pipeline = DOTParser.parse_file(pipeline)

        state = PipelineState(
            pipeline_id=str(uuid.uuid4()),
            context=dict(initial_context or {}),
            status="running",
            started_at=datetime.utcnow(),
        )

        start = pipeline.start_node()
        if start is None:
            return PipelineResult(
                pipeline_name=pipeline.name,
                status="failed",
                error="No start node found in pipeline",
            )

        t0 = datetime.utcnow()
        try:
            self._execute_node(start, pipeline, state)
            state.status = "completed"
            state.completed_at = datetime.utcnow()
        except Exception as e:
            state.status = "failed"
            state.completed_at = datetime.utcnow()
            return PipelineResult(
                pipeline_name=pipeline.name,
                status="failed",
                context=state.context,
                executions=state.executions,
                error=str(e),
                duration_ms=int((datetime.utcnow() - t0).total_seconds() * 1000),
            )

        return PipelineResult(
            pipeline_name=pipeline.name,
            status="completed",
            context=state.context,
            executions=state.executions,
            duration_ms=int((datetime.utcnow() - t0).total_seconds() * 1000),
        )

    def _execute_node(
        self,
        node: PipelineNode,
        pipeline: Pipeline,
        state: PipelineState,
    ) -> None:
        """Execute a single node and recursively follow the next edge."""
        # End node: stop recursion
        if node.type == "end":
            execution = NodeExecution(
                node_id=node.id,
                status="completed",
                started_at=datetime.utcnow(),
                completed_at=datetime.utcnow(),
            )
            state.record(execution)
            return

        execution = NodeExecution(
            node_id=node.id,
            status="running",
            started_at=datetime.utcnow(),
        )
        state.record(execution)
        state.current_node = node.id

        # Resolve handler: explicit handler attr > node type > llm fallback
        handler_name = node.handler or node.type
        handler = self._handlers.get(handler_name)
        if handler is None:
            # Unknown node type: fall back to LLM handler if node has a prompt
            handler = self._handlers.get("llm")
            if handler is None:
                execution.status = "failed"
                execution.error = f"No handler for node type '{handler_name}'"
                execution.completed_at = datetime.utcnow()
                raise ValueError(f"No handler for node type '{handler_name}'")

        try:
            updates = handler(node, state, self)
            if updates:
                state.update(updates)
            execution.status = "completed"
            execution.output = str(updates.get("output", "")) if updates else None
            execution.context_updates = updates or {}
        except Exception as e:
            execution.status = "failed"
            execution.error = str(e)
            execution.completed_at = datetime.utcnow()
            raise

        execution.completed_at = datetime.utcnow()

        # Find the next edge
        next_edge = self._resolve_next_edge(node, pipeline, state)
        if next_edge is None:
            return  # No outgoing edges: pipeline terminates here

        next_node = pipeline.nodes.get(next_edge.target)
        if next_node is None:
            raise ValueError(
                f"Edge target '{next_edge.target}' is not defined in the pipeline"
            )

        self._execute_node(next_node, pipeline, state)

    def _resolve_next_edge(
        self,
        node: PipelineNode,
        pipeline: Pipeline,
        state: PipelineState,
    ) -> PipelineEdge | None:
        """Select the appropriate outgoing edge from a node.

        For nodes with a single edge, returns that edge.
        For branch nodes (multiple edges), evaluates conditions against context.
        """
        edges = pipeline.successors(node.id)

        if not edges:
            return None

        if len(edges) == 1:
            return edges[0]

        # Multiple edges: try condition matching
        ctx = state.context
        condition_result = str(ctx.get(f"{node.id}_condition", "")).lower()

        # Pass 1: look for an edge whose condition matches the stored condition result
        for edge in edges:
            cond = edge.condition
            if cond is None:
                continue
            cond_interpolated = interpolate(cond, ctx).lower()

            # Direct string match (e.g., "yes" == "yes")
            if cond_interpolated == condition_result:
                return edge

        # Pass 2: try evaluating conditions as Python boolean expressions
        for edge in edges:
            cond = edge.condition
            if cond is None:
                continue
            cond_interpolated = interpolate(cond, ctx)
            try:
                if bool(eval(cond_interpolated, {"__builtins__": {}}, dict(ctx))):
                    return edge
            except Exception:
                pass

        # Pass 3: take the first unconditional edge as default
        for edge in edges:
            if edge.condition is None:
                return edge

        # Pass 4: absolute fallback — take the first edge
        return edges[0]
