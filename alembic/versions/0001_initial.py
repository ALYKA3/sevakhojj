"""Create normalized scheme, translation, passage and embedding tables."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "schemes",
        sa.Column("id", sa.String(100), primary_key=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("summary_en", sa.Text(), nullable=False),
        sa.Column("category", sa.String(120), nullable=False),
        sa.Column("region", sa.String(120), nullable=False),
        sa.Column("status", sa.String(40), nullable=False, server_default="active"),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("application_url", sa.Text(), nullable=False),
        sa.Column("last_verified", sa.Date(), nullable=False),
        sa.Column("eligibility", sa.Text(), nullable=False),
        sa.Column("benefits", sa.Text(), nullable=False),
        sa.Column("documents", sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"), nullable=False),
        sa.Column("application_process", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_schemes_category", "schemes", ["category"])
    op.create_index("ix_schemes_region", "schemes", ["region"])
    op.create_table(
        "scheme_translations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("scheme_id", sa.String(100), sa.ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("language_code", sa.String(12), nullable=False),
        sa.Column("title", sa.Text()), sa.Column("description", sa.Text()),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("review_status", sa.String(60), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("scheme_id", "language_code", name="uq_scheme_translation_language"),
    )
    op.create_index("ix_scheme_translations_scheme_id", "scheme_translations", ["scheme_id"])
    op.create_table(
        "scheme_passages",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("scheme_id", sa.String(100), sa.ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("language_code", sa.String(12), nullable=False),
        sa.Column("section", sa.String(60), nullable=False, server_default="overview"),
        sa.Column("text", sa.Text(), nullable=False), sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("source_date", sa.Date()), sa.Column("review_status", sa.String(60), nullable=False),
        sa.UniqueConstraint("scheme_id", "language_code", "section", name="uq_scheme_passage_language_section"),
    )
    op.create_index("ix_scheme_passages_scheme_id", "scheme_passages", ["scheme_id"])
    op.create_table(
        "scheme_embeddings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("scheme_id", sa.String(100), sa.ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("model_id", sa.String(200), nullable=False), sa.Column("dimensions", sa.Integer(), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("vector", sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("scheme_id", "model_id", "content_hash", name="uq_scheme_embedding_content"),
    )
    op.create_index("ix_scheme_embeddings_scheme_id", "scheme_embeddings", ["scheme_id"])


def downgrade():
    op.drop_table("scheme_embeddings")
    op.drop_table("scheme_passages")
    op.drop_table("scheme_translations")
    op.drop_table("schemes")
