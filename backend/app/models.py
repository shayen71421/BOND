from datetime import datetime, timezone
from enum import StrEnum
from ipaddress import ip_address
from typing import Any
from urllib.parse import urlparse
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, HttpUrl, field_validator


class EntityType(StrEnum):
    USERNAME = "Username"
    EMAIL = "Email"
    DOMAIN = "Domain"
    IP_ADDRESS = "IP Address"
    HOSTNAME = "Hostname"
    ASN = "ASN"
    ORGANIZATION = "Organization"
    SOCIAL_PROFILE = "Social Profile"
    EVIDENCE = "Evidence"
    INVESTIGATION = "Investigation"


class RelationshipType(StrEnum):
    LINKED_TO = "linked_to"
    OBSERVED_IN = "observed_in"
    USES_DOMAIN = "uses_domain"
    RESOLVES_TO = "resolves_to"
    ROUTED_BY = "routed_by"
    REGISTERED_TO = "registered_to"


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


class DomainInvestigationRequest(BaseModel):
    domain: str = Field(min_length=1, max_length=253)

    @field_validator("domain")
    @classmethod
    def validate_domain(cls, value: str) -> str:
        normalized = value.strip().lower().rstrip(".")
        if "://" in normalized:
            parsed = urlparse(normalized)
            normalized = parsed.hostname or ""
        labels = normalized.split(".")
        if len(labels) < 2:
            raise ValueError("domain must include at least one dot")
        for label in labels:
            if not label or len(label) > 63:
                raise ValueError("domain labels must be between 1 and 63 characters")
            if label.startswith("-") or label.endswith("-"):
                raise ValueError("domain labels may not start or end with hyphen")
            if any(character not in "abcdefghijklmnopqrstuvwxyz0123456789-" for character in label):
                raise ValueError("domain may only contain letters, numbers, dots, and hyphens")
        return normalized


class EmailInvestigationRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized.count("@") != 1:
            raise ValueError("email must contain one @ separator")
        local_part, domain = normalized.split("@", 1)
        if not local_part or len(local_part) > 64:
            raise ValueError("email local part must be between 1 and 64 characters")
        DomainInvestigationRequest(domain=domain)
        allowed = set("abcdefghijklmnopqrstuvwxyz0123456789.!#$%&'*+/=?^_`{|}~-")
        if any(character not in allowed for character in local_part):
            raise ValueError("email local part contains unsupported characters")
        if local_part.startswith(".") or local_part.endswith(".") or ".." in local_part:
            raise ValueError("email local part has invalid dot placement")
        return normalized


class IPInvestigationRequest(BaseModel):
    ip: str = Field(min_length=3, max_length=45)

    @field_validator("ip")
    @classmethod
    def validate_ip(cls, value: str) -> str:
        normalized = value.strip()
        try:
            parsed = ip_address(normalized)
        except ValueError as exc:
            raise ValueError("ip must be a valid IPv4 or IPv6 address") from exc
        if parsed.is_private or parsed.is_loopback or parsed.is_link_local or parsed.is_multicast or parsed.is_unspecified:
            raise ValueError("ip must be a public IPv4 or IPv6 address")
        return str(parsed)
