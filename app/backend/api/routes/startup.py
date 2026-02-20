import asyncio
import hashlib
import os
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.backend.core.graph import GraphState, build_graph, calculate_health
from app.backend.core.llm_client import LLMAuthError, LLMRateLimitError
from app.backend.core.parser import parse_spec_file
from app.backend.core.watcher import FileDiffEvent, SpecWatcher
from app.backend.db.models import DependencyEdge, SpecGraph, SpecNode
from app.backend.db.session import SessionLocal, get_db

router = APIRouter()


def _node_to_dict(node: SpecNode) -> dict:
    return {
        "id": node.id,
        "graph_id": node.graph_id,
        "type": node.type,
        "level": node.level,
        "content": node.content,
        "status": node.status,
        "confidence": node.confidence,
        "last_synced": node.last_synced.isoformat(),
        "driven_by": node.driven_by,
        "tags": node.tags,
        "file_path": node.file_path,
        "file_line": node.file_line,
        "checksum": node.checksum,
    }


def _edge_to_dict(edge: DependencyEdge) -> dict:
    return {
        "id": edge.id,
        "source_node_id": edge.source_node_id,
        "target_node_id": edge.target_node_id,
        "edge_type": edge.edge_type,
        "confidence": edge.confidence,
        "impact_weight": edge.impact_weight,
        "evidence": edge.evidence,
    }


def _upsert_nodes(
    db: Session,
    graph_id: str,
    parsed_nodes: list[dict],
    on_disk_ids: set[str],
) -> tuple[list[SpecNode], list[str]]:
    """Upsert SpecNode records, mark missing as error. Return (all_nodes, changed_file_paths)."""
    changed_files: list[str] = []
    now = datetime.utcnow()

    for parsed in parsed_nodes:
        node_id = parsed["id"]
        existing: SpecNode | None = db.get(SpecNode, node_id)

        if existing is None:
            node = SpecNode(
                id=node_id,
                graph_id=graph_id,
                type=parsed["type"],
                level=parsed["level"],
                content=parsed["content"],
                status=parsed["status"],
                confidence=parsed["confidence"],
                last_synced=now,
                driven_by=parsed["driven_by"],
                tags=parsed["tags"],
                file_path=parsed["file_path"],
                file_line=parsed["file_line"],
                checksum=parsed["checksum"],
            )
            db.add(node)
            changed_files.append(parsed["file_path"])
        else:
            old_checksum = existing.checksum
            new_checksum = parsed["checksum"]
            existing.type = parsed["type"]
            existing.level = parsed["level"]
            existing.content = parsed["content"]
            existing.status = parsed["status"]
            existing.confidence = parsed["confidence"]
            existing.last_synced = now
            existing.driven_by = parsed["driven_by"]
            existing.tags = parsed["tags"]
            existing.file_path = parsed["file_path"]
            existing.file_line = parsed["file_line"]
            existing.checksum = new_checksum
            if old_checksum != new_checksum:
                changed_files.append(parsed["file_path"])

    db.flush()

    # Mark nodes not found on disk as error
    all_db_nodes: list[SpecNode] = db.query(SpecNode).filter_by(graph_id=graph_id).all()
    for node in all_db_nodes:
        if node.id not in on_disk_ids:
            node.status = "error"

    db.commit()
    return all_db_nodes, changed_files


def _build_dependency_edges(
    db: Session, graph_id: str, parsed_nodes: list[dict]
) -> list[DependencyEdge]:
    """Create DependencyEdge records from driven_by fields."""
    node_ids_in_graph: set[str] = {
        n.id for n in db.query(SpecNode).filter_by(graph_id=graph_id).all()
    }

    for parsed in parsed_nodes:
        node_id = parsed["id"]
        for upstream_id in parsed.get("driven_by", []):
            if upstream_id not in node_ids_in_graph:
                continue
            # Check if edge already exists
            existing_edge = (
                db.query(DependencyEdge)
                .filter_by(source_node_id=upstream_id, target_node_id=node_id)
                .first()
            )
            if existing_edge is None:
                edge = DependencyEdge(
                    id=str(uuid4()),
                    source_node_id=upstream_id,
                    target_node_id=node_id,
                    edge_type="drives",
                    confidence=1.0,
                    impact_weight=1.0,
                    evidence=None,
                )
                db.add(edge)

    db.commit()
    return db.query(DependencyEdge).all()


def _make_watcher_callback(app_state: Any) -> Any:
    """Return a callback for SpecWatcher that handles external file diffs."""

    def callback(event: FileDiffEvent) -> None:
        if event.source == "internal":
            return

        loop: asyncio.AbstractEventLoop = app_state.event_loop

        async def _handle() -> None:
            db: Session = SessionLocal()
            try:
                parsed = parse_spec_file(event.path)
                node_id = parsed["id"]
                existing: SpecNode | None = db.get(SpecNode, node_id)
                now = datetime.utcnow()

                if existing is not None:
                    if event.event_type == "deleted":
                        existing.status = "error"
                    else:
                        existing.content = parsed["content"]
                        existing.checksum = parsed["checksum"]
                        existing.status = "invalidated"
                        existing.last_synced = now
                    db.commit()

                # Recalculate health
                all_nodes: list[SpecNode] = db.query(SpecNode).all()
                node_dicts = [
                    {"id": n.id, "status": n.status} for n in all_nodes
                ]
                health = calculate_health(node_dicts)

                all_edges = db.query(DependencyEdge).all()
                graph_update = {
                    "type": "graph_update",
                    "nodes": [_node_to_dict(n) for n in all_nodes],
                    "edges": [_edge_to_dict(e) for e in all_edges],
                    "health": health,
                }
                asyncio.run_coroutine_threadsafe(
                    app_state.connection_manager.broadcast(graph_update),
                    loop,
                )

                # LLM impact summary if API key configured
                llm_client = app_state.llm_client
                if llm_client is not None and event.event_type != "deleted":
                    prompt = (
                        f"A spec file was externally modified: {event.path}\n"
                        f"New content: {parsed['content'][:500]}\n"
                        "Summarize the impact on the spec graph in 2-3 sentences."
                    )
                    try:
                        summary = llm_client.complete_message(
                            messages=[{"role": "user", "content": prompt}],
                            max_tokens=256,
                        )
                        alert = {
                            "type": "external_diff_alert",
                            "summary": summary,
                            "stale_nodes": [node_id],
                        }
                        asyncio.run_coroutine_threadsafe(
                            app_state.connection_manager.broadcast(alert),
                            loop,
                        )
                    except (LLMAuthError, LLMRateLimitError):
                        pass
            finally:
                db.close()

        asyncio.run_coroutine_threadsafe(_handle(), loop)

    return callback


@router.get("/startup")
async def startup(request: Request, db: Session = Depends(get_db)) -> dict:
    # Fall back to "./docs" when env var is absent OR set to empty string
    watched_paths_env: str = os.getenv("WATCHED_PATHS") or "./docs"
    watched_path_strs = [p.strip() for p in watched_paths_env.split(",") if p.strip()]
    watched_paths: list[Path] = [Path(p) for p in watched_path_strs]

    # Find all .md files recursively
    md_files: list[Path] = []
    for watch_path in watched_paths:
        if watch_path.exists():
            md_files.extend(watch_path.rglob("*.md"))

    # Parse all .md files
    parsed_nodes: list[dict] = [parse_spec_file(f) for f in md_files]
    on_disk_ids: set[str] = {p["id"] for p in parsed_nodes}

    # Ensure a SpecGraph record exists (one per root path for v.1)
    root_path_str = str(watched_paths[0]) if watched_paths else "./docs"
    spec_graph: SpecGraph | None = (
        db.query(SpecGraph).filter_by(root_path=root_path_str).first()
    )
    if spec_graph is None:
        spec_graph = SpecGraph(
            id=str(uuid4()),
            root_path=root_path_str,
            health_score=1.0,
            last_loaded=datetime.utcnow(),
        )
        db.add(spec_graph)
        db.commit()

    graph_id = spec_graph.id

    # Upsert nodes, get changed files
    all_db_nodes, changed_files = _upsert_nodes(db, graph_id, parsed_nodes, on_disk_ids)

    # Build dependency edges from driven_by
    all_db_edges = _build_dependency_edges(db, graph_id, parsed_nodes)

    # Build graph state for health
    node_dicts = [
        {
            "id": n.id,
            "status": n.status,
            "driven_by": n.driven_by,
        }
        for n in all_db_nodes
    ]
    edge_dicts = [_edge_to_dict(e) for e in all_db_edges]
    graph_state: GraphState = build_graph(node_dicts, edge_dicts)

    # Update SpecGraph health and last_loaded
    spec_graph.health_score = graph_state.health_score
    spec_graph.last_loaded = datetime.utcnow()
    db.commit()

    # Start watcher (stop existing if running)
    existing_watcher: SpecWatcher | None = request.app.state.watcher
    if existing_watcher is not None:
        existing_watcher.stop()

    callback = _make_watcher_callback(request.app.state)
    new_watcher = SpecWatcher(paths=watched_paths, callback=callback)
    new_watcher.start()
    request.app.state.watcher = new_watcher

    response_nodes = [_node_to_dict(n) for n in all_db_nodes]
    response_edges = edge_dicts
    health = graph_state.health_score

    # Schedule async LLM tasks after response
    api_key_configured = request.app.state.llm_client is not None
    manager = request.app.state.connection_manager
    llm_client = request.app.state.llm_client

    if api_key_configured:
        if changed_files:
            asyncio.create_task(
                _push_startup_diff_alert(manager, llm_client, changed_files, response_nodes)
            )
        else:
            asyncio.create_task(
                _push_stale_scan(manager, llm_client, response_nodes)
            )

    return {
        "nodes": response_nodes,
        "edges": response_edges,
        "health": health,
        "changed_files": changed_files,
    }


async def _push_startup_diff_alert(
    manager: Any,
    llm_client: Any,
    changed_files: list[str],
    nodes: list[dict],
) -> None:
    try:
        file_list = "\n".join(changed_files)
        node_count = len(nodes)
        prompt = (
            f"The following spec files changed since last startup:\n{file_list}\n"
            f"Total nodes in graph: {node_count}.\n"
            "Summarize the changes and their likely impact in 2-3 sentences."
        )
        summary = llm_client.complete_message(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=256,
        )
        stale_nodes = [n["id"] for n in nodes if n["status"] in ("stale", "invalidated")]
        await manager.broadcast(
            {
                "type": "startup_diff_alert",
                "summary": summary,
                "stale_nodes": stale_nodes,
            }
        )
    except (LLMAuthError, LLMRateLimitError):
        pass


async def _push_stale_scan(
    manager: Any,
    llm_client: Any,
    nodes: list[dict],
) -> None:
    try:
        stale = [n for n in nodes if n["status"] in ("stale", "invalidated", "contested")]
        if not stale:
            return
        stale_ids = [n["id"] for n in stale]
        node_summary = ", ".join(stale_ids)
        prompt = (
            f"These spec nodes appear stale or contested: {node_summary}.\n"
            "Briefly describe why they may need attention."
        )
        message = llm_client.complete_message(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=256,
        )
        await manager.broadcast(
            {
                "type": "stale_alert",
                "nodes": stale_ids,
                "message": message,
            }
        )
    except (LLMAuthError, LLMRateLimitError):
        pass
