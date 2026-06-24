from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.types import JSON, Uuid


class Base(DeclarativeBase):
    pass


class InvestigationRecord(Base):
    __tablename__ = "investigations"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    subject: Mapped[str] = mapped_column(String(255), index=True)
    subject_type: Mapped[str] = mapped_column(String(64), index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    result: Mapped[dict] = mapped_column(JSON)

    evidence: Mapped[list["EvidenceRecord"]] = relationship(
        back_populates="investigation",
        cascade="all, delete-orphan",
    )
    entities: Mapped[list["EntityRecord"]] = relationship(
        back_populates="investigation",
        cascade="all, delete-orphan",
    )
    relationships: Mapped[list["RelationshipRecord"]] = relationship(
        back_populates="investigation",
        cascade="all, delete-orphan",
    )
    timeline_events: Mapped[list["TimelineEventRecord"]] = relationship(
        back_populates="investigation",
        cascade="all, delete-orphan",
    )


class EvidenceRecord(Base):
    __tablename__ = "evidence"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    investigation_id: Mapped[UUID] = mapped_column(ForeignKey("investigations.id"), index=True)
    source: Mapped[str] = mapped_column(String(255), index=True)
    source_url: Mapped[str | None] = mapped_column(Text)
    discovery_method: Mapped[str] = mapped_column(String(255))
    confidence: Mapped[str] = mapped_column(String(32), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    verification_status: Mapped[str] = mapped_column(String(32), index=True)
    summary: Mapped[str] = mapped_column(Text)
    raw: Mapped[dict] = mapped_column(JSON)

    investigation: Mapped[InvestigationRecord] = relationship(back_populates="evidence")


class EntityRecord(Base):
    __tablename__ = "entities"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    investigation_id: Mapped[UUID] = mapped_column(ForeignKey("investigations.id"), index=True)
    type: Mapped[str] = mapped_column(String(64), index=True)
    label: Mapped[str] = mapped_column(String(255), index=True)
    properties: Mapped[dict] = mapped_column(JSON)
    evidence_ids: Mapped[list[str]] = mapped_column(JSON)

    investigation: Mapped[InvestigationRecord] = relationship(back_populates="entities")


class RelationshipRecord(Base):
    __tablename__ = "relationships"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    investigation_id: Mapped[UUID] = mapped_column(ForeignKey("investigations.id"), index=True)
    source_entity_id: Mapped[UUID] = mapped_column(Uuid, index=True)
    target_entity_id: Mapped[UUID] = mapped_column(Uuid, index=True)
    type: Mapped[str] = mapped_column(String(64), index=True)
    source: Mapped[str] = mapped_column(String(255), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    confidence: Mapped[str] = mapped_column(String(32), index=True)
    evidence_ids: Mapped[list[str]] = mapped_column(JSON)

    investigation: Mapped[InvestigationRecord] = relationship(back_populates="relationships")


class TimelineEventRecord(Base):
    __tablename__ = "timeline_events"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    investigation_id: Mapped[UUID] = mapped_column(ForeignKey("investigations.id"), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text)
    evidence_ids: Mapped[list[str]] = mapped_column(JSON)

    investigation: Mapped[InvestigationRecord] = relationship(back_populates="timeline_events")
