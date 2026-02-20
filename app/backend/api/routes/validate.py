import hashlib
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.backend.core.graph import build_graph, calculate_health
from app.backend.core.llm_client import LLMAuthError, LLMRateLimitError
from app.backend.core.parser import compose_file_content
from app.backend.db.models import AtomicChange, ChangeProposal, DependencyEdge, SpecNode
from app.backend.db.session import get_db

router = APIRouter()


class ValidateRequest(BaseModel):
    session_id: str
    proposal_id: str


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


def _build_validation_prompt(
    approved_changes: list[AtomicChange],
    all_nodes: list[SpecNode],
) -> str:
    node_summary = "\n".join(
        f"- {n.id} ({n.type}, {n.status}): {n.content[:100]}" for n in all_nodes[:30]
    )
    changes_summary = "\n".join(
        f"- Node {ac.target_node_id}:\n  Before: {ac.before_content[:200]}\n  After: {ac.after_content[:200]}"
        for ac in approved_changes
    )

    return (
        "You are validating a set of spec changes for semantic consistency.\n\n"
        f"Graph context ({len(all_nodes)} nodes):\n{node_summary}\n\n"
        f"Approved changes to apply:\n{changes_summary}\n\n"
        "Evaluate whether these changes are semantically consistent with the rest of the graph.\n"
        "Respond with exactly one of:\n"
        "VALIDATION_PASS - if all changes are consistent and safe to apply.\n"
        "VALIDATION_FAIL: <reason> - if any change introduces an inconsistency.\n"
    )


@router.post("/validate")
async def validate(
    request: Request, body: ValidateRequest, db: Session = Depends(get_db)
) -> dict:
    proposal: ChangeProposal | None = db.get(ChangeProposal, body.proposal_id)
    if proposal is None:
        raise HTTPException(status_code=404, detail="ChangeProposal not found")

    approved_changes: list[AtomicChange] = [
        ac for ac in proposal.atomic_changes if ac.approval_status == "approved"
    ]
    if not approved_changes:
        raise HTTPException(
            status_code=400, detail="No approved changes to validate"
        )

    llm_client = request.app.state.llm_client
    if llm_client is None:
        raise HTTPException(status_code=503, detail="LLM not configured")

    manager = request.app.state.connection_manager
    watcher = request.app.state.watcher

    # Load graph context
    all_nodes: list[SpecNode] = db.query(SpecNode).filter_by(
        graph_id=proposal.session.graph_id
    ).all()

    # Set status to validating
    proposal.status = "validating"
    db.commit()

    # Build and send validation prompt
    validation_prompt = _build_validation_prompt(approved_changes, all_nodes)

    try:
        llm_response = llm_client.complete_message(
            messages=[{"role": "user", "content": validation_prompt}],
            max_tokens=1024,
        )
    except LLMAuthError:
        proposal.status = "deciding"
        db.commit()
        await manager.broadcast({"type": "error", "code": 401})
        raise HTTPException(status_code=401, detail="LLM authentication failed")
    except LLMRateLimitError as exc:
        proposal.status = "deciding"
        db.commit()
        await manager.broadcast(
            {"type": "error", "code": 429, "retry_after": exc.retry_after}
        )
        raise HTTPException(status_code=429, detail="Rate limited")

    # Parse response
    response_upper = llm_response.strip().upper()
    if "VALIDATION_PASS" in response_upper:
        # Apply all approved changes
        now = datetime.utcnow()
        for ac in approved_changes:
            node: SpecNode | None = db.get(SpecNode, ac.target_node_id)
            if node is None:
                continue

            file_path = Path(node.file_path)

            # Mark as internal write before writing
            if watcher is not None:
                watcher.mark_internal_write(file_path)

            # Write file — preserve existing frontmatter, replace body only
            full_content = compose_file_content(file_path, ac.after_content)
            try:
                file_path.write_text(full_content, encoding="utf-8")
            except OSError:
                pass

            # Checksum over the full file content written to disk
            new_checksum = hashlib.sha256(full_content.encode("utf-8")).hexdigest()
            node.content = ac.after_content
            node.checksum = new_checksum
            node.status = "fresh"
            node.last_synced = now

            ac.validation_status = "pass"

        proposal.status = "applied"
        db.commit()

        # Recalculate health and push graph_update
        all_nodes_updated: list[SpecNode] = db.query(SpecNode).filter_by(
            graph_id=proposal.session.graph_id
        ).all()
        all_edges: list[DependencyEdge] = db.query(DependencyEdge).all()
        node_dicts = [{"id": n.id, "status": n.status} for n in all_nodes_updated]
        health = calculate_health(node_dicts)

        await manager.broadcast(
            {
                "type": "graph_update",
                "nodes": [_node_to_dict(n) for n in all_nodes_updated],
                "edges": [_edge_to_dict(e) for e in all_edges],
                "health": health,
            }
        )

        return {"status": "pass", "message": "Changes validated and written to disk."}

    else:
        # VALIDATION_FAIL
        fail_reason = llm_response.strip()
        # Strip the VALIDATION_FAIL prefix if present
        if "VALIDATION_FAIL" in llm_response.upper():
            colon_idx = llm_response.upper().find("VALIDATION_FAIL")
            remainder = llm_response[colon_idx + len("VALIDATION_FAIL"):].lstrip(": ").strip()
            fail_reason = remainder if remainder else llm_response.strip()

        # Push clarification_request event
        await manager.broadcast(
            {
                "type": "clarification_request",
                "message": fail_reason,
            }
        )

        # Reset proposal to deciding (approved set retained)
        proposal.status = "deciding"
        db.commit()

        return {"status": "fail", "message": fail_reason}
