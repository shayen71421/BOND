from datetime import datetime, timezone
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, HttpUrl, field_validator


class EntityType(StrEnum):
    USERNAME = "Username"
    SOCIAL_PROFILE = "Social Profile"
    EVIDENCE = "Evidence"
    INVESTIGATION = "Investigation"


class RelationshipType(StrEnum):
    LINKED_TO = "linked_to"
    OBSERVED_IN = "observed_in"


class VerificationStatus(StrEnum):
    OBSERVED = "observed"
    UNVERIFIED = "unverified"
    ERROR = "error"


class Confidence(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Evidence(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    source: str
    source_url: HttpUrl | None = None
    discovery_method: str
    confidence: Confidence
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    verification_status: VerificationStatus
    summary: str
    raw: dict[str, Any] = Field(default_factory=dict)


class Entity(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    type: EntityType
    label: str
    properties: dict[str, Any] = Field(default_factory=dict)
    evidence_ids: list[UUID] = Field(default_factory=list)


class Relationship(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    source_entity_id: UUID
    target_entity_id: UUID
    type: RelationshipType
    source: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    confidence: Confidence
    evidence_ids: list[UUID] = Field(default_factory=list)


class TimelineEvent(BaseModel):
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    title: str
    description: str
    evidence_ids: list[UUID] = Field(default_factory=list)


class GraphNode(BaseModel):
    id: str
    label: str
    type: EntityType
    confidence: Confidence | None = None
    evidence_ids: list[UUID] = Field(default_factory=list)


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    label: RelationshipType
    confidence: Confidence
    evidence_ids: list[UUID] = Field(default_factory=list)


class InvestigationGraph(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class ReasoningResult(BaseModel):
    provider: str
    observations: list[str]
    hypotheses: list[str]
    suggested_next_actions: list[str]
    risk_indicators: list[str]
    confidence_assessment: str


class InvestigationReport(BaseModel):
    executive_summary: str
    entities_identified: list[str]
    evidence: list[str]
    relationship_analysis: list[str]
    investigation_timeline: list[str]
    recommended_next_steps: list[str]
    confidence_assessment: str


class InvestigationResult(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    subject: str
    subject_type: EntityType
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime | None = None
    entities: list[Entity]
    evidence: list[Evidence]
    relationships: list[Relationship]
    timeline: list[TimelineEvent]
    graph: InvestigationGraph
    reasoning: ReasoningResult
    report: InvestigationReport


class InvestigationSummary(BaseModel):
    id: UUID
    subject: str
    subject_type: EntityType
    started_at: datetime
    completed_at: datetime | None = None
    evidence_count: int = 0


class UsernameInvestigationRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        normalized = value.strip()
        allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-")
        if not normalized or any(character not in allowed for character in normalized):
            raise ValueError("username may only contain letters, numbers, dot, underscore, or hyphen")
        return normalized
