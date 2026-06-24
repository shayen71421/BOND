"""create investigation tables

Revision ID: 20260624_0001
Revises: 
Create Date: 2026-06-24
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "20260624_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "investigations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("subject", sa.String(length=255), nullable=False),
        sa.Column("subject_type", sa.String(length=64), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_investigations_completed_at", "investigations", ["completed_at"])
    op.create_index("ix_investigations_started_at", "investigations", ["started_at"])
    op.create_index("ix_investigations_subject", "investigations", ["subject"])
    op.create_index("ix_investigations_subject_type", "investigations", ["subject_type"])

    op.create_table(
        "entities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("investigation_id", sa.Uuid(), nullable=False),
        sa.Column("type", sa.String(length=64), nullable=False),
        sa.Column("label", sa.String(length=255), nullable=False),
        sa.Column("properties", sa.JSON(), nullable=False),
        sa.Column("evidence_ids", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["investigation_id"], ["investigations.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_entities_investigation_id", "entities", ["investigation_id"])
    op.create_index("ix_entities_label", "entities", ["label"])
    op.create_index("ix_entities_type", "entities", ["type"])

    op.create_table(
        "evidence",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("investigation_id", sa.Uuid(), nullable=False),
        sa.Column("source", sa.String(length=255), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("discovery_method", sa.String(length=255), nullable=False),
        sa.Column("confidence", sa.String(length=32), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("raw", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["investigation_id"], ["investigations.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_evidence_confidence", "evidence", ["confidence"])
    op.create_index("ix_evidence_investigation_id", "evidence", ["investigation_id"])
    op.create_index("ix_evidence_source", "evidence", ["source"])
    op.create_index("ix_evidence_timestamp", "evidence", ["timestamp"])
    op.create_index("ix_evidence_verification_status", "evidence", ["verification_status"])

    op.create_table(
        "relationships",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("investigation_id", sa.Uuid(), nullable=False),
        sa.Column("source_entity_id", sa.Uuid(), nullable=False),
        sa.Column("target_entity_id", sa.Uuid(), nullable=False),
        sa.Column("type", sa.String(length=64), nullable=False),
        sa.Column("source", sa.String(length=255), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confidence", sa.String(length=32), nullable=False),
        sa.Column("evidence_ids", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["investigation_id"], ["investigations.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_relationships_confidence", "relationships", ["confidence"])
    op.create_index("ix_relationships_investigation_id", "relationships", ["investigation_id"])
    op.create_index("ix_relationships_source", "relationships", ["source"])
    op.create_index("ix_relationships_source_entity_id", "relationships", ["source_entity_id"])
    op.create_index("ix_relationships_target_entity_id", "relationships", ["target_entity_id"])
    op.create_index("ix_relationships_timestamp", "relationships", ["timestamp"])
    op.create_index("ix_relationships_type", "relationships", ["type"])

    op.create_table(
        "timeline_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("investigation_id", sa.Uuid(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("evidence_ids", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["investigation_id"], ["investigations.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_timeline_events_investigation_id", "timeline_events", ["investigation_id"])
    op.create_index("ix_timeline_events_timestamp", "timeline_events", ["timestamp"])
    op.create_index("ix_timeline_events_title", "timeline_events", ["title"])


def downgrade() -> None:
    op.drop_index("ix_timeline_events_title", table_name="timeline_events")
    op.drop_index("ix_timeline_events_timestamp", table_name="timeline_events")
    op.drop_index("ix_timeline_events_investigation_id", table_name="timeline_events")
    op.drop_table("timeline_events")
    op.drop_index("ix_relationships_type", table_name="relationships")
    op.drop_index("ix_relationships_timestamp", table_name="relationships")
    op.drop_index("ix_relationships_target_entity_id", table_name="relationships")
    op.drop_index("ix_relationships_source_entity_id", table_name="relationships")
    op.drop_index("ix_relationships_source", table_name="relationships")
    op.drop_index("ix_relationships_investigation_id", table_name="relationships")
    op.drop_index("ix_relationships_confidence", table_name="relationships")
    op.drop_table("relationships")
    op.drop_index("ix_evidence_verification_status", table_name="evidence")
    op.drop_index("ix_evidence_timestamp", table_name="evidence")
    op.drop_index("ix_evidence_source", table_name="evidence")
    op.drop_index("ix_evidence_investigation_id", table_name="evidence")
    op.drop_index("ix_evidence_confidence", table_name="evidence")
    op.drop_table("evidence")
    op.drop_index("ix_entities_type", table_name="entities")
    op.drop_index("ix_entities_label", table_name="entities")
    op.drop_index("ix_entities_investigation_id", table_name="entities")
    op.drop_table("entities")
    op.drop_index("ix_investigations_subject_type", table_name="investigations")
    op.drop_index("ix_investigations_subject", table_name="investigations")
    op.drop_index("ix_investigations_started_at", table_name="investigations")
    op.drop_index("ix_investigations_completed_at", table_name="investigations")
    op.drop_table("investigations")
