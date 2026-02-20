from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.backend.core.graph import calculate_health
from app.backend.db.models import DependencyEdge, SpecNode
from app.backend.db.session import get_db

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


@router.get("/nodes")
def get_nodes(db: Session = Depends(get_db)) -> dict:
    all_nodes: list[SpecNode] = db.query(SpecNode).all()
    all_edges: list[DependencyEdge] = db.query(DependencyEdge).all()

    node_dicts = [{"id": n.id, "status": n.status} for n in all_nodes]
    health = calculate_health(node_dicts)

    return {
        "nodes": [_node_to_dict(n) for n in all_nodes],
        "edges": [_edge_to_dict(e) for e in all_edges],
        "health": health,
    }


@router.get("/node/{node_id}/content")
def get_node_content(node_id: str, db: Session = Depends(get_db)) -> dict:
    node: SpecNode | None = db.get(SpecNode, node_id)
    if node is None:
        raise HTTPException(status_code=404, detail=f"Node '{node_id}' not found")

    file_path = Path(node.file_path)
    try:
        content = file_path.read_text(encoding="utf-8")
    except OSError:
        raise HTTPException(
            status_code=404,
            detail=f"File not found on disk: {node.file_path}",
        )

    return {"content": content, "file_path": node.file_path}
