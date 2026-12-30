from datetime import datetime, timezone

from sqlalchemy import JSON, ForeignKey, LargeBinary
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def now():
    return datetime.now(timezone.utc).isoformat()


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[str] = mapped_column(primary_key=True)
    legal_name: Mapped[str]
    data: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(default="SUBMITTED")
    created_at: Mapped[str] = mapped_column(default=now)
    reviewer_name: Mapped[str | None] = mapped_column(nullable=True)
    review_remarks: Mapped[str | None] = mapped_column(nullable=True)
    review_started_at: Mapped[str | None] = mapped_column(nullable=True)
    reviewed_at: Mapped[str | None] = mapped_column(nullable=True)

    documents: Mapped[list["Document"]] = relationship(
        cascade="all, delete-orphan"
    )
    events: Mapped[list["AuditEvent"]] = relationship(
        cascade="all, delete-orphan"
    )
    followups: Mapped[list["FollowupRequest"]] = relationship(
        cascade="all, delete-orphan", order_by="FollowupRequest.id"
    )

    execution_runs: Mapped[list["ExecutionRun"]] = relationship(
        cascade="all, delete-orphan", order_by="ExecutionRun.id"
    )

    @property
    def current_documents(self):
        """Only these count as evidence; replaced ones are history."""
        return [d for d in self.documents if d.replacement is None]


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(primary_key=True)
    application_id: Mapped[str] = mapped_column(
        ForeignKey("applications.id"), index=True
    )
    doc_type: Mapped[str]
    original_name: Mapped[str]
    stored_name: Mapped[str]
    mime: Mapped[str]
    size: Mapped[int]

    extraction: Mapped["DocumentExtraction | None"] = relationship(
        cascade="all, delete-orphan",
        uselist=False,
    )
    replacement: Mapped["DocumentReplacement | None"] = relationship(
        foreign_keys="DocumentReplacement.old_document_id",
        cascade="all, delete-orphan",
        uselist=False,
    )

    blob: Mapped["DocumentBlob | None"] = relationship(
        cascade="all, delete-orphan",
        uselist=False,
    )


class DocumentBlob(Base):
    __tablename__ = "document_blobs"

    document_id: Mapped[str] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"),
        primary_key=True,
    )
    content: Mapped[bytes] = mapped_column(LargeBinary)


class DocumentExtraction(Base):
    __tablename__ = "document_extractions"

    document_id: Mapped[str] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"),
        primary_key=True,
    )
    status: Mapped[str]
    extraction_method: Mapped[str | None] = mapped_column(nullable=True)
    page_count: Mapped[int] = mapped_column(default=0)
    character_count: Mapped[int] = mapped_column(default=0)
    fields: Mapped[dict] = mapped_column(JSON, default=dict)
    warnings: Mapped[list] = mapped_column(JSON, default=list)
    processed_at: Mapped[str] = mapped_column(default=now)


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[str] = mapped_column(
        ForeignKey("applications.id"), index=True
    )
    action: Mapped[str]
    at: Mapped[str] = mapped_column(default=now)


# New tables rather than new columns, so existing databases need no migration
class DocumentReplacement(Base):
    __tablename__ = "document_replacements"

    old_document_id: Mapped[str] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True
    )
    new_document_id: Mapped[str] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), unique=True
    )
    replaced_at: Mapped[str] = mapped_column(default=now)


class FollowupRequest(Base):
    __tablename__ = "followup_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[str] = mapped_column(
        ForeignKey("applications.id"), index=True
    )
    message: Mapped[str]
    created_at: Mapped[str] = mapped_column(default=now)


# Snapshot of what processing did. Written once, never updated.
class ExecutionRun(Base):
    __tablename__ = "execution_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[str] = mapped_column(
        ForeignKey("applications.id"), index=True
    )
    run_type: Mapped[str]
    created_at: Mapped[str] = mapped_column(default=now)
    stages: Mapped[list["ExecutionStage"]] = relationship(
        cascade="all, delete-orphan", order_by="ExecutionStage.position"
    )


class ExecutionStage(Base):
    __tablename__ = "execution_stages"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("execution_runs.id"), index=True)
    position: Mapped[int]
    key: Mapped[str]
    name: Mapped[str]
    status: Mapped[str]
    started_at: Mapped[str]
    completed_at: Mapped[str]
    summary: Mapped[str]
