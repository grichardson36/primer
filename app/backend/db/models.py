from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class SpecGraph(Base):
    __tablename__ = "spec_graphs"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    root_path: Mapped[str] = mapped_column(String(255), nullable=False)
    health_score: Mapped[float] = mapped_column(Float, default=1.0)
    last_loaded: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    nodes: Mapped[list["SpecNode"]] = relationship("SpecNode", back_populates="graph")
    sessions: Mapped[list["Session"]] = relationship("Session", back_populates="graph")


class SpecNode(Base):
    __tablename__ = "spec_nodes"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    graph_id: Mapped[str] = mapped_column(
        String(255), ForeignKey("spec_graphs.id"), nullable=False
    )
    type: Mapped[str] = mapped_column(String(255), nullable=False)
    level: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(255), nullable=False, default="fresh")
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    last_synced: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    driven_by: Mapped[list] = mapped_column(JSON, default=list)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    file_path: Mapped[str] = mapped_column(String(255), nullable=False)
    file_line: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    checksum: Mapped[str | None] = mapped_column(String(64), nullable=True)

    graph: Mapped["SpecGraph"] = relationship("SpecGraph", back_populates="nodes")
    outgoing_edges: Mapped[list["DependencyEdge"]] = relationship(
        "DependencyEdge",
        foreign_keys="DependencyEdge.source_node_id",
        back_populates="source_node",
    )
    incoming_edges: Mapped[list["DependencyEdge"]] = relationship(
        "DependencyEdge",
        foreign_keys="DependencyEdge.target_node_id",
        back_populates="target_node",
    )
    atomic_changes: Mapped[list["AtomicChange"]] = relationship(
        "AtomicChange", back_populates="target_node"
    )


class DependencyEdge(Base):
    __tablename__ = "dependency_edges"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    source_node_id: Mapped[str] = mapped_column(
        String(255), ForeignKey("spec_nodes.id"), nullable=False
    )
    target_node_id: Mapped[str] = mapped_column(
        String(255), ForeignKey("spec_nodes.id"), nullable=False
    )
    edge_type: Mapped[str] = mapped_column(String(255), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    impact_weight: Mapped[float] = mapped_column(Float, default=1.0)
    evidence: Mapped[str | None] = mapped_column(Text, nullable=True)

    source_node: Mapped["SpecNode"] = relationship(
        "SpecNode",
        foreign_keys=[source_node_id],
        back_populates="outgoing_edges",
    )
    target_node: Mapped["SpecNode"] = relationship(
        "SpecNode",
        foreign_keys=[target_node_id],
        back_populates="incoming_edges",
    )


class Session(Base):
    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    graph_id: Mapped[str] = mapped_column(
        String(255), ForeignKey("spec_graphs.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    llm_model: Mapped[str] = mapped_column(String(255), nullable=False)
    api_key_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    graph: Mapped["SpecGraph"] = relationship("SpecGraph", back_populates="sessions")
    messages: Mapped[list["Message"]] = relationship(
        "Message", back_populates="session"
    )
    proposals: Mapped[list["ChangeProposal"]] = relationship(
        "ChangeProposal", back_populates="session"
    )
    file_diffs: Mapped[list["FileDiff"]] = relationship(
        "FileDiff", back_populates="session"
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    session_id: Mapped[str] = mapped_column(
        String(255), ForeignKey("sessions.id"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    referenced_node_ids: Mapped[list] = mapped_column(JSON, default=list)

    session: Mapped["Session"] = relationship("Session", back_populates="messages")
    triggered_proposals: Mapped[list["ChangeProposal"]] = relationship(
        "ChangeProposal",
        foreign_keys="ChangeProposal.trigger_message_id",
        back_populates="trigger_message",
    )


class ChangeProposal(Base):
    __tablename__ = "change_proposals"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    session_id: Mapped[str] = mapped_column(
        String(255), ForeignKey("sessions.id"), nullable=False
    )
    proposed_by: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    status: Mapped[str] = mapped_column(
        String(255), nullable=False, default="pending"
    )
    trigger_message_id: Mapped[str | None] = mapped_column(
        String(255), ForeignKey("messages.id"), nullable=True
    )

    session: Mapped["Session"] = relationship(
        "Session", back_populates="proposals"
    )
    trigger_message: Mapped["Message | None"] = relationship(
        "Message",
        foreign_keys=[trigger_message_id],
        back_populates="triggered_proposals",
    )
    atomic_changes: Mapped[list["AtomicChange"]] = relationship(
        "AtomicChange", back_populates="proposal"
    )


class AtomicChange(Base):
    __tablename__ = "atomic_changes"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    proposal_id: Mapped[str] = mapped_column(
        String(255), ForeignKey("change_proposals.id"), nullable=False
    )
    target_node_id: Mapped[str] = mapped_column(
        String(255), ForeignKey("spec_nodes.id"), nullable=False
    )
    before_content: Mapped[str] = mapped_column(Text, nullable=False)
    after_content: Mapped[str] = mapped_column(Text, nullable=False)
    approval_status: Mapped[str] = mapped_column(
        String(255), nullable=False, default="pending"
    )
    validation_status: Mapped[str] = mapped_column(
        String(255), nullable=False, default="pending"
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    proposal: Mapped["ChangeProposal"] = relationship(
        "ChangeProposal", back_populates="atomic_changes"
    )
    target_node: Mapped["SpecNode"] = relationship(
        "SpecNode", back_populates="atomic_changes"
    )


class FileDiff(Base):
    __tablename__ = "file_diffs"

    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    session_id: Mapped[str] = mapped_column(
        String(255), ForeignKey("sessions.id"), nullable=False
    )
    file_path: Mapped[str] = mapped_column(String(255), nullable=False)
    before_content: Mapped[str] = mapped_column(Text, nullable=False)
    after_content: Mapped[str] = mapped_column(Text, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    source: Mapped[str] = mapped_column(String(255), nullable=False)
    injected_to_llm: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    session: Mapped["Session"] = relationship("Session", back_populates="file_diffs")


__all__ = [
    "Base",
    "SpecGraph",
    "SpecNode",
    "DependencyEdge",
    "Session",
    "Message",
    "ChangeProposal",
    "AtomicChange",
    "FileDiff",
]
