from datetime import datetime, timezone

from app.core.config import Settings
from app.db.repository import InvestigationRepository
from app.models import (
    Confidence,
    Entity,
    EntityType,
    Evidence,
    GraphEdge,
    GraphNode,
    InvestigationGraph,
    InvestigationReport,
    InvestigationResult,
    InvestigationSummary,
    Relationship,
    RelationshipType,
    TimelineEvent,
    VerificationStatus,
)
from app.services.public_profiles import PublicProfileCollector
from app.services.reasoning import ReasoningEngine


class InvestigationService:
    def __init__(
        self,
        settings: Settings,
        collector: PublicProfileCollector | None = None,
        reasoning_engine: ReasoningEngine | None = None,
        repository: InvestigationRepository | None = None,
    ) -> None:
        self.settings = settings
        self.collector = collector or PublicProfileCollector()
        self.reasoning_engine = reasoning_engine or ReasoningEngine(settings)
        self.repository = repository

    async def investigate_username(self, username: str) -> InvestigationResult:
        started_at = datetime.now(timezone.utc)
        evidence = await self.collector.investigate_username(username)
        username_entity = Entity(type=EntityType.USERNAME, label=username)
        entities = [username_entity]
        relationships: list[Relationship] = []

        for item in evidence:
            if item.verification_status != VerificationStatus.OBSERVED:
                continue
            profile = Entity(
                type=EntityType.SOCIAL_PROFILE,
                label=f"{item.source}: {username}",
                properties={"url": str(item.source_url) if item.source_url else None},
                evidence_ids=[item.id],
            )
            entities.append(profile)
            relationships.append(
                Relationship(
                    source_entity_id=username_entity.id,
                    target_entity_id=profile.id,
                    type=RelationshipType.LINKED_TO,
                    source=item.source,
                    confidence=item.confidence,
                    evidence_ids=[item.id],
                )
            )

        username_entity.evidence_ids = [item.id for item in evidence]
        timeline = self._timeline(username, evidence)
        graph = self._graph(entities, relationships)
        reasoning = await self.reasoning_engine.analyze(evidence)
        report = self._report(username, entities, evidence, relationships, timeline, reasoning)

        result = InvestigationResult(
            subject=username,
            subject_type=EntityType.USERNAME,
            started_at=started_at,
            completed_at=datetime.now(timezone.utc),
            entities=entities,
            evidence=evidence,
            relationships=relationships,
            timeline=timeline,
            graph=graph,
            reasoning=reasoning,
            report=report,
        )
        if self.repository is not None:
            self.repository.save(result)
        return result

    def get_investigation(self, investigation_id) -> InvestigationResult | None:
        if self.repository is None:
            return None
        return self.repository.get(investigation_id)

    def list_investigations(self, limit: int, offset: int) -> list[InvestigationSummary]:
        if self.repository is None:
            return []
        return self.repository.list(limit=limit, offset=offset)

    def _timeline(self, username: str, evidence: list[Evidence]) -> list[TimelineEvent]:
        events = [
            TimelineEvent(
                title="Investigation Started",
                description=f"Username investigation started for '{username}'.",
            )
        ]
        for item in evidence:
            if item.verification_status == VerificationStatus.OBSERVED:
                title = "Username Found"
            elif item.verification_status == VerificationStatus.ERROR:
                title = "Source Check Failed"
            else:
                title = "Source Checked"
            events.append(
                TimelineEvent(
                    timestamp=item.timestamp,
                    title=title,
                    description=item.summary,
                    evidence_ids=[item.id],
                )
            )
        return events

    def _graph(self, entities: list[Entity], relationships: list[Relationship]) -> InvestigationGraph:
        node_confidence: dict[str, Confidence] = {}
        for relationship in relationships:
            node_confidence[str(relationship.target_entity_id)] = relationship.confidence

        nodes = [
            GraphNode(
                id=str(entity.id),
                label=entity.label,
                type=entity.type,
                confidence=node_confidence.get(str(entity.id)),
                evidence_ids=entity.evidence_ids,
            )
            for entity in entities
        ]
        edges = [
            GraphEdge(
                id=str(relationship.id),
                source=str(relationship.source_entity_id),
                target=str(relationship.target_entity_id),
                label=relationship.type,
                confidence=relationship.confidence,
                evidence_ids=relationship.evidence_ids,
            )
            for relationship in relationships
        ]
        return InvestigationGraph(nodes=nodes, edges=edges)

    def _report(
        self,
        username: str,
        entities: list[Entity],
        evidence: list[Evidence],
        relationships: list[Relationship],
        timeline: list[TimelineEvent],
        reasoning,
    ) -> InvestigationReport:
        observed = [item for item in evidence if item.verification_status == VerificationStatus.OBSERVED]
        return InvestigationReport(
            executive_summary=(
                f"Username '{username}' was checked against {len(evidence)} public sources. "
                f"{len(observed)} possible public profile(s) were observed."
            ),
            entities_identified=[f"{entity.type}: {entity.label}" for entity in entities],
            evidence=[item.summary for item in evidence],
            relationship_analysis=[
                f"{relationship.type} relationship from {relationship.source_entity_id} to {relationship.target_entity_id} "
                f"based on {relationship.source} evidence."
                for relationship in relationships
            ],
            investigation_timeline=[f"{event.title}: {event.description}" for event in timeline],
            recommended_next_steps=reasoning.suggested_next_actions,
            confidence_assessment=reasoning.confidence_assessment,
        )
