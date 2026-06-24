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
from app.services.public_internet import PublicInternetCollector
from app.services.public_profiles import PublicProfileCollector
from app.services.reasoning import ReasoningEngine


class InvestigationService:
    def __init__(
        self,
        settings: Settings,
        collector: PublicProfileCollector | None = None,
        internet_collector: PublicInternetCollector | None = None,
        reasoning_engine: ReasoningEngine | None = None,
        repository: InvestigationRepository | None = None,
    ) -> None:
        self.settings = settings
        self.collector = collector or PublicProfileCollector()
        self.internet_collector = internet_collector or PublicInternetCollector()
        self.reasoning_engine = reasoning_engine or ReasoningEngine(settings)
        self.repository = repository

    async def investigate_username(self, username: str) -> InvestigationResult:
        started_at = datetime.now(timezone.utc)
        evidence = await self.collector.investigate_username(username)
        entities, relationships = self._username_entities(username, evidence)
        return await self._build_result(
            subject=username,
            subject_type=EntityType.USERNAME,
            started_at=started_at,
            entities=entities,
            evidence=evidence,
            relationships=relationships,
        )

    async def investigate_domain(self, domain: str) -> InvestigationResult:
        started_at = datetime.now(timezone.utc)
        evidence = await self.internet_collector.investigate_domain(domain)
        entities, relationships = self._domain_entities(domain, evidence)
        return await self._build_result(
            subject=domain,
            subject_type=EntityType.DOMAIN,
            started_at=started_at,
            entities=entities,
            evidence=evidence,
            relationships=relationships,
        )

    async def investigate_email(self, email: str) -> InvestigationResult:
        started_at = datetime.now(timezone.utc)
        evidence = await self.internet_collector.investigate_email(email)
        entities, relationships = self._email_entities(email, evidence)
        return await self._build_result(
            subject=email,
            subject_type=EntityType.EMAIL,
            started_at=started_at,
            entities=entities,
            evidence=evidence,
            relationships=relationships,
        )

    async def investigate_ip(self, ip: str) -> InvestigationResult:
        started_at = datetime.now(timezone.utc)
        evidence = await self.internet_collector.investigate_ip(ip)
        entities, relationships = self._ip_entities(ip, evidence)
        return await self._build_result(
            subject=ip,
            subject_type=EntityType.IP_ADDRESS,
            started_at=started_at,
            entities=entities,
            evidence=evidence,
            relationships=relationships,
        )

    async def _build_result(
        self,
        subject: str,
        subject_type: EntityType,
        started_at: datetime,
        entities: list[Entity],
        evidence: list[Evidence],
        relationships: list[Relationship],
    ) -> InvestigationResult:
        timeline = self._timeline(subject_type, subject, evidence)
        graph = self._graph(entities, relationships)
        reasoning = await self.reasoning_engine.analyze(evidence)
        report = self._report(subject_type, subject, entities, evidence, relationships, timeline, reasoning)

        result = InvestigationResult(
            subject=subject,
            subject_type=subject_type,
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

    def _username_entities(self, username: str, evidence: list[Evidence]) -> tuple[list[Entity], list[Relationship]]:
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
        return entities, relationships

    def _domain_entities(self, domain: str, evidence: list[Evidence]) -> tuple[list[Entity], list[Relationship]]:
        domain_entity = Entity(type=EntityType.DOMAIN, label=domain, evidence_ids=[item.id for item in evidence])
        entities = [domain_entity]
        relationships: list[Relationship] = []
        self._append_dns_entities(domain_entity, entities, relationships, evidence)
        self._append_rdap_entities(domain_entity, entities, relationships, evidence)
        return entities, relationships

    def _email_entities(self, email: str, evidence: list[Evidence]) -> tuple[list[Entity], list[Relationship]]:
        domain = email.rsplit("@", 1)[1]
        email_entity = Entity(type=EntityType.EMAIL, label=email, evidence_ids=[item.id for item in evidence])
        domain_evidence = next((item for item in evidence if item.source == "Email Address"), None)
        domain_entity = Entity(
            type=EntityType.DOMAIN,
            label=domain,
            evidence_ids=[domain_evidence.id] if domain_evidence else [],
        )
        entities = [email_entity, domain_entity]
        relationships = [
            Relationship(
                source_entity_id=email_entity.id,
                target_entity_id=domain_entity.id,
                type=RelationshipType.USES_DOMAIN,
                source="Email Address",
                confidence=Confidence.HIGH,
                evidence_ids=[domain_evidence.id] if domain_evidence else [],
            )
        ]
        self._append_dns_entities(domain_entity, entities, relationships, evidence)
        self._append_rdap_entities(domain_entity, entities, relationships, evidence)
        return entities, relationships

    def _ip_entities(self, ip: str, evidence: list[Evidence]) -> tuple[list[Entity], list[Relationship]]:
        ip_entity = Entity(type=EntityType.IP_ADDRESS, label=ip, evidence_ids=[item.id for item in evidence])
        entities = [ip_entity]
        relationships: list[Relationship] = []
        for item in evidence:
            if item.verification_status != VerificationStatus.OBSERVED:
                continue
            if item.source == "Reverse DNS" and item.raw.get("hostname"):
                hostname = Entity(
                    type=EntityType.HOSTNAME,
                    label=item.raw["hostname"],
                    properties={"aliases": item.raw.get("aliases", [])},
                    evidence_ids=[item.id],
                )
                entities.append(hostname)
                relationships.append(
                    Relationship(
                        source_entity_id=ip_entity.id,
                        target_entity_id=hostname.id,
                        type=RelationshipType.OBSERVED_IN,
                        source=item.source,
                        confidence=item.confidence,
                        evidence_ids=[item.id],
                    )
                )
            if item.source == "RDAP IP":
                asn = item.raw.get("asn") or item.raw.get("autnum")
                if asn:
                    asn_entity = Entity(type=EntityType.ASN, label=f"AS{asn}", evidence_ids=[item.id])
                    entities.append(asn_entity)
                    relationships.append(
                        Relationship(
                            source_entity_id=ip_entity.id,
                            target_entity_id=asn_entity.id,
                            type=RelationshipType.ROUTED_BY,
                            source=item.source,
                            confidence=item.confidence,
                            evidence_ids=[item.id],
                        )
                    )
                org_name = item.raw.get("name") or item.raw.get("network", {}).get("name")
                if org_name:
                    org_entity = Entity(type=EntityType.ORGANIZATION, label=org_name, evidence_ids=[item.id])
                    entities.append(org_entity)
                    relationships.append(
                        Relationship(
                            source_entity_id=ip_entity.id,
                            target_entity_id=org_entity.id,
                            type=RelationshipType.REGISTERED_TO,
                            source=item.source,
                            confidence=item.confidence,
                            evidence_ids=[item.id],
                        )
                    )
        return entities, relationships

    def _append_dns_entities(
        self,
        domain_entity: Entity,
        entities: list[Entity],
        relationships: list[Relationship],
        evidence: list[Evidence],
    ) -> None:
        for item in evidence:
            if item.source != "DNS" or item.verification_status != VerificationStatus.OBSERVED:
                continue
            for record in item.raw.get("records", []):
                ip_entity = Entity(
                    type=EntityType.IP_ADDRESS,
                    label=record["value"],
                    properties={"record_type": record["record_type"]},
                    evidence_ids=[item.id],
                )
                entities.append(ip_entity)
                relationships.append(
                    Relationship(
                        source_entity_id=domain_entity.id,
                        target_entity_id=ip_entity.id,
                        type=RelationshipType.RESOLVES_TO,
                        source=item.source,
                        confidence=item.confidence,
                        evidence_ids=[item.id],
                    )
                )

    def _append_rdap_entities(
        self,
        domain_entity: Entity,
        entities: list[Entity],
        relationships: list[Relationship],
        evidence: list[Evidence],
    ) -> None:
        for item in evidence:
            if item.source != "RDAP Domain" or item.verification_status != VerificationStatus.OBSERVED:
                continue
            registrar = item.raw.get("registrar") or item.raw.get("name")
            if not registrar:
                continue
            registrar_entity = Entity(type=EntityType.ORGANIZATION, label=registrar, evidence_ids=[item.id])
            entities.append(registrar_entity)
            relationships.append(
                Relationship(
                    source_entity_id=domain_entity.id,
                    target_entity_id=registrar_entity.id,
                    type=RelationshipType.REGISTERED_TO,
                    source=item.source,
                    confidence=item.confidence,
                    evidence_ids=[item.id],
                )
            )

    def get_investigation(self, investigation_id) -> InvestigationResult | None:
        if self.repository is None:
            return None
        return self.repository.get(investigation_id)

    def list_investigations(self, limit: int, offset: int) -> list[InvestigationSummary]:
        if self.repository is None:
            return []
        return self.repository.list(limit=limit, offset=offset)

    def _timeline(self, subject_type: EntityType, subject: str, evidence: list[Evidence]) -> list[TimelineEvent]:
        events = [
            TimelineEvent(
                title="Investigation Started",
                description=f"{subject_type} investigation started for '{subject}'.",
            )
        ]
        for item in evidence:
            if item.verification_status == VerificationStatus.OBSERVED:
                title = "Public Signal Observed"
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
        subject_type: EntityType,
        subject: str,
        entities: list[Entity],
        evidence: list[Evidence],
        relationships: list[Relationship],
        timeline: list[TimelineEvent],
        reasoning,
    ) -> InvestigationReport:
        observed = [item for item in evidence if item.verification_status == VerificationStatus.OBSERVED]
        return InvestigationReport(
            executive_summary=(
                f"{subject_type} '{subject}' was checked against {len(evidence)} public source(s). "
                f"{len(observed)} public signal(s) were observed."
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
