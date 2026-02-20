import json
import re
from datetime import datetime
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.backend.core.graph import build_graph
from app.backend.core.llm_client import LLMAuthError, LLMRateLimitError
from app.backend.core.propagator import propagate_change
from app.backend.db.models import AtomicChange, ChangeProposal, DependencyEdge, SpecNode
from app.backend.db.session import get_db

router = APIRouter()


class DecideRequest(BaseModel):
    atomic_change_id: str
    decision: str  # accept | try_variant | reject | ask_more
    session_id: str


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


def _update_proposal_status(db: Session, proposal: ChangeProposal) -> str:
    """Derive and update ChangeProposal.status from its AtomicChanges state machine."""
    changes: list[AtomicChange] = proposal.atomic_changes
    if not changes:
        return proposal.status

    undecided = [c for c in changes if c.approval_status == "pending"]
    approved = [c for c in changes if c.approval_status == "approved"]

    if undecided:
        # At least one decision has been made, others still pending
        new_status = "deciding"
    else:
        # All decided
        if approved:
            new_status = "ready_to_validate"
        else:
            new_status = "fully_rejected"

    proposal.status = new_status
    db.commit()
    return new_status


def _get_downstream_nodes(db: Session, graph_id: str, target_node_id: str) -> list[dict]:
    all_nodes = db.query(SpecNode).filter_by(graph_id=graph_id).all()
    all_edges = db.query(DependencyEdge).all()
    node_dicts = [
        {"id": n.id, "status": n.status, "driven_by": n.driven_by}
        for n in all_nodes
    ]
    edge_dicts = [
        {
            "id": e.id,
            "source_node_id": e.source_node_id,
            "target_node_id": e.target_node_id,
            "edge_type": e.edge_type,
            "confidence": e.confidence,
            "impact_weight": e.impact_weight,
        }
        for e in all_edges
    ]
    graph_state = build_graph(node_dicts, edge_dicts)
    downstream = propagate_change(graph_state, target_node_id)
    downstream_ids = {n["id"] for n in downstream}

    result = []
    for node in all_nodes:
        if node.id in downstream_ids:
            result.append(_node_to_dict(node))
    return result


@router.post("/decide")
async def decide(
    request: Request, body: DecideRequest, db: Session = Depends(get_db)
) -> dict:
    atomic: AtomicChange | None = db.get(AtomicChange, body.atomic_change_id)
    if atomic is None:
        raise HTTPException(status_code=404, detail="AtomicChange not found")

    proposal: ChangeProposal | None = db.get(ChangeProposal, atomic.proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="ChangeProposal not found")

    target_node: SpecNode | None = db.get(SpecNode, atomic.target_node_id)
    graph_id = target_node.graph_id if target_node else ""

    manager = request.app.state.connection_manager
    llm_client = request.app.state.llm_client

    if body.decision == "accept":
        atomic.approval_status = "approved"
        atomic.decided_at = datetime.utcnow()
        db.commit()

        # Re-run BFS
        downstream_nodes = _get_downstream_nodes(db, graph_id, atomic.target_node_id)

        proposal_status = _update_proposal_status(db, proposal)

        return {
            "status": "accepted",
            "downstream_nodes": downstream_nodes,
            "proposal_status": proposal_status,
        }

    elif body.decision == "try_variant":
        if llm_client is None:
            raise HTTPException(status_code=503, detail="LLM not configured")

        prompt = (
            f"Propose a variant for this spec change.\n"
            f"Target node: {atomic.target_node_id}\n"
            f"Current content (before): {atomic.before_content}\n"
            f"Proposed change (after): {atomic.after_content}\n"
            "Propose an alternative version that achieves the same goal differently."
        )

        full_variant = ""
        try:
            for chunk in llm_client.stream_message(
                messages=[{"role": "user", "content": prompt}]
            ):
                full_variant += chunk
                await manager.broadcast(
                    {
                        "type": "variant_proposal",
                        "atomic_change_id": body.atomic_change_id,
                        "chunk": chunk,
                    }
                )
        except LLMAuthError:
            await manager.broadcast({"type": "error", "code": 401})
            raise HTTPException(status_code=401, detail="LLM authentication failed")
        except LLMRateLimitError as exc:
            await manager.broadcast(
                {"type": "error", "code": 429, "retry_after": exc.retry_after}
            )
            raise HTTPException(status_code=429, detail="Rate limited")

        return {"type": "streaming", "atomic_change_id": body.atomic_change_id}

    elif body.decision == "ask_more":
        return {"type": "dialogue_mode", "atomic_id": body.atomic_change_id}

    elif body.decision == "reject":
        atomic.approval_status = "rejected"
        atomic.decided_at = datetime.utcnow()
        db.commit()

        proposal_status = _update_proposal_status(db, proposal)

        return {
            "status": "rejected",
            "downstream_nodes": [],
            "proposal_status": proposal_status,
        }

    else:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid decision '{body.decision}'. Must be one of: accept, try_variant, reject, ask_more",
        )
