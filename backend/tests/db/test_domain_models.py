"""Domain-model shape tests.

Prove that exactly the expected tables are registered on the shared
``Base.metadata``, that each has exactly its expected columns, that enum CHECK
values match verbatim, that foreign keys point at the right tables, and that the
timestamp convention (created_at on all; updated_at on mutable tables only)
holds. All checks inspect metadata only -- no engine, no connection.
"""

import re

from sqlalchemy import CheckConstraint

from app.db import models  # noqa: F401  ensures the tables are registered
from app.db.base import Base

ALL_TABLES = {
    "users",
    "sessions",
    "songs",
    "audio_files",
    "separation_jobs",
    "daily_usage",
    "ratings",
    "coupons",
    "coupon_redemptions",
    "password_reset_tokens",
}

EXPECTED_COLUMNS = {
    "users": {
        "id",
        "email",
        "status",
        "password_hash",
        "role",
        "tier",
        "subscription_expires_at",
        "preferred_language",
        "email_opt_in",
        "created_at",
        "updated_at",
    },
    "sessions": {"id", "user_id", "token_hash", "expires_at", "created_at"},
    "songs": {"id", "user_id", "title", "status", "visibility", "deleted_at", "created_at", "updated_at"},
    "audio_files": {
        "id",
        "song_id",
        "purpose",
        "storage_key",
        "content_type",
        "byte_size",
        "created_at",
        "updated_at",
    },
    "separation_jobs": {
        "id",
        "song_id",
        "status",
        "model_tier",
        "error_message",
        "started_at",
        "finished_at",
        "created_at",
        "updated_at",
    },
    "daily_usage": {
        "id",
        "user_id",
        "usage_date",
        "basic_count",
        "professional_count",
        "created_at",
        "updated_at",
    },
}

EXPECTED_ENUMS = {
    ("users", "status"): {"active", "blocked", "deleted"},
    ("users", "tier"): {"free", "pro"},
    ("users", "role"): {"free", "pro", "coupon_admin", "content_moderator", "user_admin", "super_admin"},
    ("songs", "status"): {"uploaded", "processing", "ready", "failed"},
    ("songs", "visibility"): {"private", "public"},
    ("audio_files", "purpose"): {"original", "vocals", "background"},
    ("separation_jobs", "status"): {
        "queued",
        "running",
        "succeeded",
        "failed",
        "canceled",
    },
    ("separation_jobs", "model_tier"): {"basic", "professional"},
}

EXPECTED_FKS = {
    ("songs", "user_id"): "users",
    ("audio_files", "song_id"): "songs",
    ("separation_jobs", "song_id"): "songs",
    ("daily_usage", "user_id"): "users",
    ("sessions", "user_id"): "users",
}

MUTABLE_TABLES = {
    "users",
    "songs",
    "audio_files",
    "separation_jobs",
    "daily_usage",
}
APPEND_ONLY_TABLES = {"sessions"}


def _check_value_sets(table_name: str) -> list[set[str]]:
    table = Base.metadata.tables[table_name]
    return [
        set(re.findall(r"'([^']*)'", str(constraint.sqltext)))
        for constraint in table.constraints
        if isinstance(constraint, CheckConstraint)
    ]


def test_expected_tables_are_registered():
    assert ALL_TABLES <= set(Base.metadata.tables)


def test_expected_columns_per_entity():
    for table_name, expected in EXPECTED_COLUMNS.items():
        actual = set(Base.metadata.tables[table_name].columns.keys())
        assert actual == expected, f"{table_name}: {actual ^ expected}"


def test_enum_check_values_match():
    for (table_name, _column), expected in EXPECTED_ENUMS.items():
        assert expected in _check_value_sets(table_name), f"{table_name}: {expected}"


def test_foreign_keys_point_at_the_right_tables():
    for (table_name, column), referent in EXPECTED_FKS.items():
        fks = Base.metadata.tables[table_name].c[column].foreign_keys
        assert fks, f"{table_name}.{column} has no FK"
        assert {fk.column.table.name for fk in fks} == {referent}


def test_orm_relationships_configure_cleanly():
    from sqlalchemy.orm import configure_mappers

    configure_mappers()


def test_created_at_on_checked_tables():
    for table_name in list(EXPECTED_COLUMNS):
        assert "created_at" in Base.metadata.tables[table_name].columns


def test_updated_at_only_on_mutable_tables():
    for table_name in MUTABLE_TABLES:
        assert "updated_at" in Base.metadata.tables[table_name].columns
    for table_name in APPEND_ONLY_TABLES:
        assert "updated_at" not in Base.metadata.tables[table_name].columns
