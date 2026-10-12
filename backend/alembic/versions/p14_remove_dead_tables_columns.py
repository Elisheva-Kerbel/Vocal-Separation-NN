"""Drop dead tables and dead columns.

Tables removed: tags, song_tags, usage_events, content_reports,
signed_url_grants, admin_audit_events.

Revision ID: p14_dead_cleanup
Revises: p13_pw_reset
Create Date: 2026-10-10
"""

from alembic import op
import sqlalchemy as sa

revision = "p14_dead_cleanup"
down_revision = "p13_pw_reset"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_table("song_tags")
    op.drop_table("tags")
    op.drop_table("usage_events")
    op.drop_table("content_reports")
    op.drop_table("signed_url_grants")
    op.drop_table("admin_audit_events")

    op.drop_column("songs", "rights_confirmed")
    op.drop_column("songs", "duration_seconds")

    op.drop_column("audio_files", "checksum_sha256")
    op.drop_column("audio_files", "original_filename")

    op.drop_column("daily_usage", "successful_count")


def downgrade() -> None:
    op.add_column(
        "daily_usage",
        sa.Column("successful_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "audio_files",
        sa.Column("original_filename", sa.String(255), nullable=True),
    )
    op.add_column(
        "audio_files",
        sa.Column("checksum_sha256", sa.String(64), nullable=True),
    )
    op.add_column(
        "songs",
        sa.Column("duration_seconds", sa.Numeric(), nullable=True),
    )
    op.add_column(
        "songs",
        sa.Column("rights_confirmed", sa.Boolean(), server_default="false", nullable=False),
    )

    op.create_table(
        "usage_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("song_id", sa.Uuid(), nullable=False),
        sa.Column("separation_job_id", sa.Uuid(), sa.ForeignKey("separation_jobs.id"), nullable=True),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("song_id", name="uq_usage_events_song_id"),
    )

    op.create_table(
        "admin_audit_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("admin_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("target_type", sa.String(32), nullable=False),
        sa.Column("target_id", sa.String(64), nullable=False),
        sa.Column("detail", sa.String(1024), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "signed_url_grants",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("audio_file_id", sa.Uuid(), sa.ForeignKey("audio_files.id"), nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("grant_type", sa.String(16), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("grant_type IN ('listen', 'download')", name="grant_type_allowed"),
    )
    op.create_table(
        "content_reports",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("song_id", sa.Uuid(), sa.ForeignKey("songs.id"), nullable=False),
        sa.Column("reporter_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("reason", sa.String(256), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="pending"),
        sa.Column("resolved_by", sa.Uuid(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('pending', 'reviewed', 'actioned', 'dismissed')", name="report_status_allowed"),
    )

    op.create_table(
        "tags",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("slug", sa.String(64), unique=True, nullable=False),
        sa.Column("label", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "song_tags",
        sa.Column("song_id", sa.Uuid(), sa.ForeignKey("songs.id"), primary_key=True),
        sa.Column("tag_id", sa.Uuid(), sa.ForeignKey("tags.id"), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
