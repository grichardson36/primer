"""
Parse Graphviz DOT files into Pipeline objects.
Implements a minimal DOT parser sufficient for Attractor pipeline files.
"""
from __future__ import annotations

import pathlib
import re
from dataclasses import dataclass, field


@dataclass
class PipelineNode:
    """A node in a pipeline graph."""

    id: str
    attrs: dict[str, str] = field(default_factory=dict)

    @property
    def type(self) -> str:
        """Node type: 'llm', 'start', 'end', 'human', 'branch', 'shell', etc."""
        return self.attrs.get("type", "llm")

    @property
    def prompt(self) -> str:
        """LLM prompt template."""
        return self.attrs.get("prompt", "")

    @property
    def model(self) -> str | None:
        """Model override for this node."""
        return self.attrs.get("model")

    @property
    def handler(self) -> str | None:
        """Custom handler name override."""
        return self.attrs.get("handler")

    @property
    def condition(self) -> str | None:
        """Branch condition expression."""
        return self.attrs.get("condition")

    @property
    def label(self) -> str:
        """Display label (defaults to node id)."""
        return self.attrs.get("label", self.id)

    def __repr__(self) -> str:
        return f"PipelineNode(id={self.id!r}, type={self.type!r})"


@dataclass
class PipelineEdge:
    """A directed edge between two nodes."""

    source: str
    target: str
    attrs: dict[str, str] = field(default_factory=dict)

    @property
    def condition(self) -> str | None:
        """Edge condition for conditional branching."""
        return self.attrs.get("condition")

    @property
    def label(self) -> str | None:
        """Display label for the edge."""
        return self.attrs.get("label")

    def __repr__(self) -> str:
        return f"PipelineEdge({self.source!r} -> {self.target!r})"


@dataclass
class Pipeline:
    """A parsed pipeline graph."""

    name: str
    nodes: dict[str, PipelineNode] = field(default_factory=dict)
    edges: list[PipelineEdge] = field(default_factory=list)
    attrs: dict[str, str] = field(default_factory=dict)

    def successors(self, node_id: str) -> list[PipelineEdge]:
        """Return all edges leaving the given node."""
        return [e for e in self.edges if e.source == node_id]

    def predecessors(self, node_id: str) -> list[PipelineEdge]:
        """Return all edges entering the given node."""
        return [e for e in self.edges if e.target == node_id]

    def start_node(self) -> PipelineNode | None:
        """Find the start node.

        Prefers nodes with type=start; falls back to nodes with no predecessors.
        """
        # Explicit start node
        for node in self.nodes.values():
            if node.type == "start":
                return node

        # Nodes with no incoming edges
        all_targets = {e.target for e in self.edges}
        for node in self.nodes.values():
            if node.id not in all_targets:
                return node

        # Last fallback: first node
        return next(iter(self.nodes.values()), None)

    def topological_sort(self) -> list[str]:
        """Return nodes in topological order (best-effort, handles cycles)."""
        visited: set[str] = set()
        result: list[str] = []

        def dfs(node_id: str) -> None:
            if node_id in visited:
                return
            visited.add(node_id)
            for edge in self.successors(node_id):
                dfs(edge.target)
            result.append(node_id)

        start = self.start_node()
        if start:
            dfs(start.id)

        # Add any remaining unvisited nodes
        for node_id in self.nodes:
            if node_id not in visited:
                dfs(node_id)

        result.reverse()
        return result


class DOTParser:
    """Minimal Graphviz DOT parser for Attractor pipeline files.

    Supports:
    - digraph and graph declarations
    - Node statements: id [key=value, ...]
    - Edge statements: src -> tgt [key=value, ...]
    - Quoted and unquoted attribute values
    - Multi-line attribute values in quotes
    - // line comments and /* */ block comments
    """

    # Match attribute key=value pairs (handles quoted and unquoted values)
    _ATTR_RE = re.compile(
        r'(\w+)\s*=\s*(?:"((?:[^"\\]|\\.)*)"|([^\s,\]]+))',
        re.DOTALL,
    )

    # Match node statements: id [attrs] — allows newlines inside [...]
    _NODE_STMT_RE = re.compile(
        r'^\s*(\w+)\s*(?:\[(.*?)\])?\s*;?\s*$',
        re.DOTALL,
    )

    # Match edge statements: src -> tgt [attrs] — allows newlines inside [...]
    _EDGE_STMT_RE = re.compile(
        r'^\s*(\w+)\s*-[->]\s*(\w+)\s*(?:\[(.*?)\])?\s*;?\s*$',
        re.DOTALL,
    )

    # Graph-level attribute statements
    _GRAPH_ATTR_RE = re.compile(
        r'^\s*(rankdir|label|bgcolor|fontsize|splines|nodesep|ranksep)\s*=\s*'
        r'(?:"([^"]*?)"|(\S+))\s*;?\s*$'
    )

    # Keywords that are not node names
    _KEYWORDS = frozenset({"graph", "digraph", "subgraph", "node", "edge", "strict"})

    def parse(self, text: str) -> Pipeline:
        """Parse DOT source text into a Pipeline."""
        # Extract graph name
        name_match = re.search(r'(?:strict\s+)?(?:digraph|graph)\s+(\w+)\s*\{', text)
        name = name_match.group(1) if name_match else "pipeline"

        pipeline = Pipeline(name=name)

        # Strip comments
        text = re.sub(r'//[^\n]*', '', text)
        text = re.sub(r'/\*.*?\*/', '', text, flags=re.DOTALL)

        # Extract content between outermost braces
        brace_start = text.find('{')
        brace_end = text.rfind('}')
        if brace_start == -1 or brace_end == -1:
            raise ValueError("No graph body found in DOT file (missing braces)")

        body = text[brace_start + 1:brace_end]

        # Parse all statements
        for stmt in self._split_statements(body):
            stmt = stmt.strip().rstrip(';').strip()
            if not stmt:
                continue

            # Edge statement: A -> B [attrs]
            edge_match = self._EDGE_STMT_RE.match(stmt)
            if edge_match:
                src = edge_match.group(1)
                tgt = edge_match.group(2)
                attrs = self._parse_attrs(edge_match.group(3) or "")
                pipeline.edges.append(PipelineEdge(source=src, target=tgt, attrs=attrs))
                # Ensure both nodes exist (with default attrs)
                if src not in pipeline.nodes:
                    pipeline.nodes[src] = PipelineNode(id=src)
                if tgt not in pipeline.nodes:
                    pipeline.nodes[tgt] = PipelineNode(id=tgt)
                continue

            # Node statement: A [attrs]
            node_match = self._NODE_STMT_RE.match(stmt)
            if node_match:
                node_id = node_match.group(1)
                if node_id in self._KEYWORDS:
                    continue
                attrs = self._parse_attrs(node_match.group(2) or "")
                if node_id in pipeline.nodes:
                    pipeline.nodes[node_id].attrs.update(attrs)
                else:
                    pipeline.nodes[node_id] = PipelineNode(id=node_id, attrs=attrs)
                continue

            # Graph-level attribute
            ga_match = self._GRAPH_ATTR_RE.match(stmt)
            if ga_match:
                key = ga_match.group(1)
                val = ga_match.group(2) or ga_match.group(3) or ""
                pipeline.attrs[key] = val

        return pipeline

    def _parse_attrs(self, attrs_str: str) -> dict[str, str]:
        """Parse a comma-separated key=value attribute list."""
        result: dict[str, str] = {}
        if not attrs_str.strip():
            return result
        for m in self._ATTR_RE.finditer(attrs_str):
            key = m.group(1)
            # Group 2: quoted value (with escape processing)
            # Group 3: unquoted value
            val = m.group(2) if m.group(2) is not None else (m.group(3) or "")
            # Unescape escaped quotes in quoted values
            val = val.replace('\\"', '"').replace('\\n', '\n').replace('\\t', '\t')
            result[key] = val
        return result

    def _split_statements(self, body: str) -> list[str]:
        """Split DOT body into individual statements, respecting braces, brackets, and quotes.

        Handles:
        - Semicolons as statement terminators
        - Newlines as implicit terminators (when not inside brackets/quotes)
        - Multi-line node/edge definitions with [...] attribute lists
        - Quoted strings (no splitting inside quotes)
        - Nested braces (for subgraphs)
        """
        stmts: list[str] = []
        brace_depth = 0    # {} depth (subgraphs)
        bracket_depth = 0  # [] depth (attribute lists)
        in_quote = False
        escape_next = False
        current: list[str] = []

        for char in body:
            if escape_next:
                current.append(char)
                escape_next = False
                continue

            if char == '\\' and in_quote:
                current.append(char)
                escape_next = True
                continue

            if char == '"':
                in_quote = not in_quote
                current.append(char)
                continue

            if in_quote:
                current.append(char)
                continue

            if char == '{':
                brace_depth += 1
                current.append(char)
            elif char == '}':
                brace_depth -= 1
                current.append(char)
            elif char == '[':
                bracket_depth += 1
                current.append(char)
            elif char == ']':
                bracket_depth -= 1
                current.append(char)
            elif char == ';' and brace_depth == 0 and bracket_depth == 0:
                stmt = ''.join(current).strip()
                if stmt:
                    stmts.append(stmt)
                current = []
            elif char == '\n' and brace_depth == 0 and bracket_depth == 0:
                # Newline is only a statement separator when not inside [...] or {...}
                stmt = ''.join(current).strip()
                if stmt:
                    stmts.append(stmt)
                current = []
            else:
                current.append(char)

        # Flush remaining content
        stmt = ''.join(current).strip()
        if stmt:
            stmts.append(stmt)

        return stmts

    @classmethod
    def parse_file(cls, path: str) -> Pipeline:
        """Parse a DOT file from disk."""
        text = pathlib.Path(path).read_text(encoding="utf-8")
        return cls().parse(text)
