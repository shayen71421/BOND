from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.db.models import (
    EntityRecord,
    EvidenceRecord,
    InvestigationRecord,
    RelationshipRecord,
    TimelineEventRecord,
)
from app.models import InvestigationResult, InvestigationSummary


class InvestigationRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def save(self, investigation: InvestigationResult) -> InvestigationResult:
        payload = investigation.model_dump(mode="json")
        record = InvestigationRecord(
            id=investigation.id,
            subject=investigation.subject,
            subject_type=investigation.subject_type,
            started_at=investigation.started_at,
            completed_at=investigation.completed_at,
            result=payload,
        )
        record.evidence = [
            EvidenceRecord(
                id=item.id,
                investigation_id=investigation.id,
                source=item.source,
                source_url=str(item.source_url) if item.source_url else None,
                discovery_method=item.discovery_method,
                confidence=item.confidence,
                timestamp=item.timestamp,
                verification_status=item.verification_status,
                summary=item.summary,
                raw=item.raw,
            )
            for item in investigation.evidence
        ]
        record.entities = [
            EntityRecord(
                id=item.id,
                investigation_id=investigation.id,
                type=item.type,
                label=item.label,
                properties=item.properties,
                evidence_ids=[str(evidence_id) for evidence_id in item.evidence_ids],
            )
            for item in investigation.entities
        ]
        record.relationships = [
            RelationshipRecord(
                id=item.id,
                investigation_id=investigation.id,
                source_entity_id=item.source_entity_id,
                target_entity_id=item.target_entity_id,
                type=item.type,
                source=item.source,
                timestamp=item.timestamp,
                confidence=item.confidence,
                evidence_ids=[str(evidence_id) for evidence_id in item.evidence_ids],
            )
            for item in investigation.relationships
        ]
        record.timeline_events = [
            TimelineEventRecord(
                investigation_id=investigation.id,
                timestamp=item.timestamp,
                title=item.title,
                description=item.description,
                evidence_ids=[str(evidence_id) for evidence_id in item.evidence_ids],
            )
            for item in investigation.timeline
        ]

        self.session.add(record)
        self.session.commit()
        return investigation

    def get(self, investigation_id: UUID) -> InvestigationResult | None:
        record = self.session.get(InvestigationRecord, investigation_id)
        if record is None:
            return None
        return InvestigationResult.model_validate(record.result)

    def list(self, limit: int, offset: int) -> list[InvestigationSummary]:
        statement: Select[tuple[InvestigationRecord, int]] = (
            select(InvestigationRecord, func.count(EvidenceRecord.id).label("evidence_count"))
            .outerjoin(EvidenceRecord, EvidenceRecord.investigation_id == InvestigationRecord.id)
            .group_by(InvestigationRecord.id)
            .order_by(InvestigationRecord.started_at.desc())
            .limit(limit)
            .offset(offset)
        )
        rows = self.session.execute(statement).all()
        return [
            InvestigationSummary(
                id=record.id,
                subject=record.subject,
                subject_type=record.subject_type,
                started_at=record.started_at,
                completed_at=record.completed_at,
                evidence_count=evidence_count,
            )
            for record, evidence_count in rows
        ]
