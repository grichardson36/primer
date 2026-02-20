import json
import re
from datetime import datetime
from typing import Any, AsyncGenerator
from uuid import uuid4

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.backend.core.graph import build_graph, calculate_health
from app.backend.core.llm_client import LLMAuthError, LLMRateLimitError
from app.backend.core.propagator import propagate_change
from app.backend.db.models import (
    AtomicChange,
    ChangeProposal,
    DependencyEdge,
    FileDiff,
    Message,
    SpecGraph,
    SpecNode,
)
from app.backend.db.models import Session as DBSession
from app.backend.db.session import get_db

router = APIRouter()

_SYSTEM_TEMPLATE = """\
You are a spec management assistant for the primer project.
Current graph has {N} nodes with health score {H:.0%}.
Nodes: {node_summary}

When proposing changes, respond with a JSON block:
{{"type": "ChangeProposal", "atomic_changes": [{{"target_node_id": "...", "before": "...", "after": "...", "rationale": "..."}}]}}

When detecting a conflict: CONFLICT {{"node_id": "...", "explanation": "...", "precedent": "..."}}

Otherwise respond conversationally.\
"""


class ChatRequest(BaseModel):
    session_id: str = ""
    message: str
    input_type: str = "text"
    atomic_id: str | None = None


def _node_to_dict(node: SpecNode) -> dict:
    return {
        "id": node.id,
        "type": node.type,
        "level": node.level,
        "content": node.content,
        "status": node.status,
        "confidence": node.confidence,
        "file_path": node.file_path,
    }


def _build_system_prompt(db: Session, graph_id: str) -> str:
    nodes: list[SpecNode] = db.query(SpecNode).filter_by(graph_id=graph_id).all()
    node_dicts = [{"id": n.id, "status": n.status} for n in nodes]
    health = calculate_health(node_dicts)
    node_summary = "; ".join(
        f"{n.id} ({n.type}, {n.status})" for n in nodes[:50]
    )
    if len(nodes) > 50:
        node_summary += f" ... and {len(nodes) - 50} more"
    return _SYSTEM_TEMPLATE.format(
        N=len(nodes), H=health, node_summary=node_summary
    )


def _get_or_create_session(
    db: Session, session_id: str, llm_model: str
) -> DBSession:
    if session_id:
        existing: DBSession | None = db.get(DBSession, session_id)
        if existing is not None:
            return existing

    # Find graph_id from first SpecGraph or create placeholder
    graph = db.query(SpecGraph).first()
    graph_id = graph.id if graph else str(uuid4())

    new_session = DBSession(
        id=str(uuid4()),
        graph_id=graph_id,
        created_at=datetime.utcnow(),
        llm_model=llm_model,
        api_key_hash="",
    )
    db.add(new_session)
    db.commit()
    return new_session


def _collect_pending_diffs(db: Session, session_id: str) -> list[FileDiff]:
    diffs: list[FileDiff] = (
        db.query(FileDiff)
        .filter_by(session_id=session_id, injected_to_llm=False)
        .all()
    )
    for diff in diffs:
        diff.injected_to_llm = True
    db.commit()
    return diffs


def _build_messages_payload(
    db: Session,
    session_id: str,
    user_message: str,
    pending_diffs: list[FileDiff],
    atomic_id: str | None,
) -> list[dict]:
    history: list[Message] = (
        db.query(Message)
        .filter_by(session_id=session_id)
        .order_by(Message.created_at.asc())
        .all()
    )

    messages: list[dict] = []

    # Prepend file diff context if any
    if pending_diffs:
        diff_text_parts: list[str] = []
        for diff in pending_diffs:
            diff_text_parts.append(
                f"File changed: {diff.file_path}\n"
                f"Before:\n{diff.before_content[:300]}\n"
                f"After:\n{diff.after_content[:300]}"
            )
        diff_context = "External file changes detected:\n\n" + "\n\n---\n\n".join(
            diff_text_parts
        )
        messages.append({"role": "user", "content": diff_context})
        messages.append(
            {
                "role": "assistant",
                "content": "I've noted the external file changes. I'll factor them into my responses.",
            }
        )

    # Add session history
    for msg in history:
        role = "assistant" if msg.role == "llm" else "user"
        messages.append({"role": role, "content": msg.content})

    # Scoped atomic context
    if atomic_id:
        atomic: AtomicChange | None = db.get(AtomicChange, atomic_id)
        if atomic is not None:
            context = (
                f"[Context: discussing AtomicChange {atomic_id} targeting node "
                f"{atomic.target_node_id}. Before: {atomic.before_content[:200]}. "
                f"After: {atomic.after_content[:200]}]"
            )
            messages.append({"role": "user", "content": context})
            messages.append(
                {
                    "role": "assistant",
                    "content": "Understood, I'll focus on that specific change.",
                }
            )

    messages.append({"role": "user", "content": user_message})
    return messages


def _create_change_proposal(
    db: Session,
    session_id: str,
    trigger_message_id: str,
    proposal_data: dict,
) -> tuple[ChangeProposal, list[AtomicChange]]:
    proposal = ChangeProposal(
        id=str(uuid4()),
        session_id=session_id,
        proposed_by="llm",
        created_at=datetime.utcnow(),
        status="pending",
        trigger_message_id=trigger_message_id,
    )
    db.add(proposal)
    db.flush()

    atomic_changes: list[AtomicChange] = []
    for ac_data in proposal_data.get("atomic_changes", []):
        ac = AtomicChange(
            id=str(uuid4()),
            proposal_id=proposal.id,
            target_node_id=ac_data.get("target_node_id", ""),
            before_content=ac_data.get("before", ""),
            after_content=ac_data.get("after", ""),
            approval_status="pending",
            validation_status="pending",
            decided_at=None,
        )
        db.add(ac)
        atomic_changes.append(ac)

    db.commit()
    return proposal, atomic_changes


async def _stream_chat(
    request: Request,
    chat_req: ChatRequest,
    db: Session,
) -> AsyncGenerator[str, None]:
    manager = request.app.state.connection_manager
    llm_client = request.app.state.llm_client

    if llm_client is None:
        yield f"data: {json.dumps({'type': 'error', 'content': 'LLM not configured'})}\n\n"
        return

    model: str = getattr(llm_client, "_model", "claude-opus-4-6")
    session = _get_or_create_session(db, chat_req.session_id, model)

    # Save user message
    user_msg = Message(
        id=str(uuid4()),
        session_id=session.id,
        role="user",
        content=chat_req.message,
        created_at=datetime.utcnow(),
        referenced_node_ids=[],
    )
    db.add(user_msg)
    db.commit()

    # Collect pending diffs
    pending_diffs = _collect_pending_diffs(db, session.id)

    # Build messages payload
    messages = _build_messages_payload(
        db, session.id, chat_req.message, pending_diffs, chat_req.atomic_id
    )

    # Build system prompt
    system_prompt = _build_system_prompt(db, session.graph_id)

    # Stream LLM response
    full_response = ""
    response_type = "message"
    conflict_data: dict | None = None
    proposal_data: dict | None = None

    try:
        for chunk in llm_client.stream_message(
            messages=messages, system=system_prompt
        ):
            full_response += chunk
            yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"

    except LLMAuthError:
        await manager.broadcast({"type": "error", "code": 401})
        yield f"data: {json.dumps({'type': 'error', 'code': 401})}\n\n"
        return

    except LLMRateLimitError as exc:
        await manager.broadcast(
            {"type": "error", "code": 429, "retry_after": exc.retry_after}
        )
        yield f"data: {json.dumps({'type': 'error', 'code': 429, 'retry_after': exc.retry_after})}\n\n"
        return

    # Parse full response for structured content
    if '"type": "ChangeProposal"' in full_response or '"type":"ChangeProposal"' in full_response:
        parsed = llm_client.parse_structured_response(full_response)
        if parsed and parsed.get("type") == "ChangeProposal":
            proposal_data = parsed
            response_type = "proposal"

    conflict_match = re.search(r"CONFLICT\s+(\{[\s\S]*?\})", full_response)
    if conflict_match:
        try:
            conflict_data = json.loads(conflict_match.group(1))
            response_type = "conflict"
        except json.JSONDecodeError:
            pass

    # Save LLM message to DB
    llm_msg = Message(
        id=str(uuid4()),
        session_id=session.id,
        role="llm",
        content=full_response,
        created_at=datetime.utcnow(),
        referenced_node_ids=[],
    )
    db.add(llm_msg)
    db.commit()

    message_id = llm_msg.id

    # Handle proposal
    if response_type == "proposal" and proposal_data is not None:
        proposal, atomic_changes = _create_change_proposal(
            db, session.id, user_msg.id, proposal_data
        )

        # Run BFS for each atomic change target
        all_nodes = db.query(SpecNode).filter_by(graph_id=session.graph_id).all()
        all_edges = db.query(DependencyEdge).all()
        node_dicts = [{"id": n.id, "status": n.status, "driven_by": n.driven_by} for n in all_nodes]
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

        for ac in atomic_changes:
            downstream = propagate_change(graph_state, ac.target_node_id)
            await manager.broadcast(
                {
                    "type": "proposal_chunk",
                    "proposal_id": proposal.id,
                    "atomic_change_id": ac.id,
                    "target_node_id": ac.target_node_id,
                    "after": ac.after_content,
                    "rationale": "",
                    "downstream_nodes": [n["id"] for n in downstream],
                }
            )

        # Emit full ChangeProposal so the frontend Tray can populate
        await manager.broadcast(
            {
                "type": "proposal_ready",
                "id": proposal.id,
                "status": proposal.status,
                "proposed_by": proposal.proposed_by,
                "created_at": proposal.created_at.isoformat(),
                "atomic_changes": [
                    {
                        "id": ac.id,
                        "target_node_id": ac.target_node_id,
                        "before_content": ac.before_content,
                        "after_content": ac.after_content,
                        "approval_status": ac.approval_status,
                        "validation_status": ac.validation_status,
                    }
                    for ac in atomic_changes
                ],
            }
        )

        yield f"data: {json.dumps({'type': 'proposal', 'message_id': message_id, 'proposal_id': proposal.id})}\n\n"

    elif response_type == "conflict" and conflict_data is not None:
        await manager.broadcast(
            {
                "type": "conflict_flag",
                "node_id": conflict_data.get("node_id", ""),
                "explanation": conflict_data.get("explanation", ""),
                "precedent": conflict_data.get("precedent", ""),
            }
        )
        yield f"data: {json.dumps({'type': 'conflict', 'message_id': message_id})}\n\n"

    else:
        yield f"data: {json.dumps({'type': 'message', 'message_id': message_id})}\n\n"


@router.post("/chat")
async def chat(
    request: Request, chat_req: ChatRequest, db: Session = Depends(get_db)
) -> StreamingResponse:
    return StreamingResponse(
        _stream_chat(request, chat_req, db),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
