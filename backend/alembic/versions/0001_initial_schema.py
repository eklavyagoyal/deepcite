"""initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-03-09
"""

import os
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from pgvector.sqlalchemy import Vector

_embedding_dim = int(os.environ.get("EMBEDDING_DIMENSION", "768"))


revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


source_type = postgresql.ENUM("pdf", "web", "markdown", name="sourcetype", create_type=False)
source_status = postgresql.ENUM("pending", "processing", "ready", "failed", "archived", name="sourcestatus", create_type=False)
job_status = postgresql.ENUM("queued", "processing", "completed", "failed", name="jobstatus", create_type=False)
support_level = postgresql.ENUM("strong", "partial", "weak", "insufficient", name="supportlevel", create_type=False)


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    source_type.create(op.get_bind(), checkfirst=True)
    source_status.create(op.get_bind(), checkfirst=True)
    job_status.create(op.get_bind(), checkfirst=True)
    support_level.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "sources",
        sa.Column("id", sa.UUID(), primary_key=True, nullable=False),
        sa.Column("source_type", source_type, nullable=False),
        sa.Column("status", source_status, nullable=False),
        sa.Column("title", sa.String(length=500)),
        sa.Column("canonical_location", sa.String(length=2000), nullable=False),
        sa.Column("checksum", sa.String(length=128)),
        sa.Column("metadata_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "documents",
        sa.Column("id", sa.UUID(), primary_key=True, nullable=False),
        sa.Column("source_id", sa.UUID(), sa.ForeignKey("sources.id"), nullable=False, unique=True),
        sa.Column("current_version_id", sa.UUID(), nullable=True),
        sa.Column("latest_title", sa.String(length=500)),
        sa.Column("metadata_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "document_versions",
        sa.Column("id", sa.UUID(), primary_key=True, nullable=False),
        sa.Column("document_id", sa.UUID(), sa.ForeignKey("documents.id"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("checksum", sa.String(length=128), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("cleaned_text", sa.Text(), nullable=False),
        sa.Column("parser_name", sa.String(length=200), nullable=False),
        sa.Column("extraction_quality", sa.Float()),
        sa.Column("storage_path", sa.String(length=2000)),
        sa.Column("metadata_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("document_id", "version_number", name="uq_document_version_number"),
    )

    op.create_foreign_key(
        "fk_documents_current_version",
        "documents",
        "document_versions",
        ["current_version_id"],
        ["id"],
    )

    op.create_table(
        "chunks",
        sa.Column("id", sa.UUID(), primary_key=True, nullable=False),
        sa.Column("document_version_id", sa.UUID(), sa.ForeignKey("document_versions.id"), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("heading_path", sa.JSON(), nullable=False, server_default=sa.text("'[]'::json")),
        sa.Column("page_number", sa.Integer()),
        sa.Column("section_label", sa.String(length=500)),
        sa.Column("source_start_offset", sa.Integer()),
        sa.Column("source_end_offset", sa.Integer()),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("display_snippet", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(length=128), nullable=False),
        sa.Column("embedding_model", sa.String(length=200)),
        sa.Column("embedding", Vector(dim=_embedding_dim)),
        sa.Column("metadata_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("document_version_id", "chunk_index", name="uq_chunk_document_version_index"),
    )

    op.create_table(
        "queries",
        sa.Column("id", sa.UUID(), primary_key=True, nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("filters_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("retrieval_top_k", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("latency_ms", sa.Integer()),
    )

    op.create_table(
        "answers",
        sa.Column("id", sa.UUID(), primary_key=True, nullable=False),
        sa.Column("query_id", sa.UUID(), sa.ForeignKey("queries.id"), nullable=False),
        sa.Column("answer_text", sa.Text(), nullable=False),
        sa.Column("support_level", support_level, nullable=False),
        sa.Column("insufficient_evidence", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("conflict_detected", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("model_name", sa.String(length=200)),
        sa.Column("usage_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("raw_output_json", sa.JSON(), nullable=False, server_default=sa.text("'{}'::json")),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "answer_citations",
        sa.Column("id", sa.UUID(), primary_key=True, nullable=False),
        sa.Column("answer_id", sa.UUID(), sa.ForeignKey("answers.id"), nullable=False),
        sa.Column("chunk_id", sa.UUID(), sa.ForeignKey("chunks.id"), nullable=False),
        sa.Column("claim_index", sa.Integer(), nullable=False),
        sa.Column("citation_order", sa.Integer(), nullable=False),
        sa.Column("snippet", sa.Text(), nullable=False),
    )

    op.create_table(
        "ingestion_jobs",
        sa.Column("id", sa.UUID(), primary_key=True, nullable=False),
        sa.Column("source_id", sa.UUID(), sa.ForeignKey("sources.id"), nullable=False),
        sa.Column("status", job_status, nullable=False),
        sa.Column("progress", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("warnings_json", sa.JSON(), nullable=False, server_default=sa.text("'[]'::json")),
        sa.Column("error_json", sa.JSON()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("ingestion_jobs")
    op.drop_table("answer_citations")
    op.drop_table("answers")
    op.drop_table("queries")
    op.drop_table("chunks")
    op.drop_constraint("fk_documents_current_version", "documents", type_="foreignkey")
    op.drop_table("document_versions")
    op.drop_table("documents")
    op.drop_table("sources")

    support_level.drop(op.get_bind(), checkfirst=True)
    job_status.drop(op.get_bind(), checkfirst=True)
    source_status.drop(op.get_bind(), checkfirst=True)
    source_type.drop(op.get_bind(), checkfirst=True)

