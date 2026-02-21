"""
Pipeline execution state and context.
Tracks the runtime state of a pipeline execution including node results and shared context.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class NodeExecution:
    """Record of a single node's execution."""

    node_id: str
    status: str  # "pending", "running", "completed", "failed", "skipped"
    started_at: datetime | None = None
    completed_at: datetime | None = None
    output: str | None = None
    error: str | None = None
    context_updates: dict[str, Any] = field(default_factory=dict)

    @property
    def duration_ms(self) -> int | None:
        """Elapsed time in milliseconds, or None if not yet complete."""
        if self.started_at and self.completed_at:
            delta = self.completed_at - self.started_at
            return int(delta.total_seconds() * 1000)
        return None


@dataclass
class PipelineState:
    """Mutable state shared across all nodes in a pipeline execution."""

    pipeline_id: str
    context: dict[str, Any] = field(default_factory=dict)
    executions: list[NodeExecution] = field(default_factory=list)
    current_node: str | None = None
    status: str = "pending"  # "pending", "running", "completed", "failed"
    started_at: datetime | None = None
    completed_at: datetime | None = None

    def get(self, key: str, default: Any = None) -> Any:
        """Get a context value by key."""
        return self.context.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Set a context value."""
        self.context[key] = value

    def update(self, updates: dict[str, Any]) -> None:
        """Merge a dict of updates into the context."""
        self.context.update(updates)

    def record(self, execution: NodeExecution) -> None:
        """Record a node execution."""
        self.executions.append(execution)

    def get_execution(self, node_id: str) -> NodeExecution | None:
        """Get the most recent execution record for a node."""
        for ex in reversed(self.executions):
            if ex.node_id == node_id:
                return ex
        return None

    @property
    def completed_nodes(self) -> list[str]:
        """Return IDs of nodes that completed successfully."""
        return [
            ex.node_id for ex in self.executions
            if ex.status == "completed"
        ]

    @property
    def failed_nodes(self) -> list[str]:
        """Return IDs of nodes that failed."""
        return [
            ex.node_id for ex in self.executions
            if ex.status == "failed"
        ]
