from datetime import datetime, timezone

from sqlalchemy import JSON, ForeignKey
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
