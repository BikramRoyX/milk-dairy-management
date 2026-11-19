"""Create the current Milkroute relational schema on MySQL 8/TiDB.

Revision ID: 20261118_0001
Revises:
Create Date: 2026-11-18

This is a fresh-database baseline for an empty schema. It does not transform
existing PostgreSQL or MySQL tables or import data. Existing databases must be
inventoried and migrated separately after backup and staging validation.
"""
from alembic import op
from sqlalchemy import inspect


revision = "20261118_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    if bind.dialect.name != "mysql":
        raise RuntimeError("This baseline targets MySQL 8 or MySQL-compatible TiDB only.")
    existing_tables = set(inspect(bind).get_table_names()) - {"alembic_version"}
    if existing_tables:
        raise RuntimeError(
            "The MySQL baseline only upgrades an empty database. Existing tables require "
            "a separately reviewed data migration: " + ", ".join(sorted(existing_tables))
        )
    from extensions import db
    db.metadata.create_all(bind=bind)


def downgrade():
    raise RuntimeError(
        "The initial baseline cannot be downgraded because that would destroy project data. "
        "Use a verified backup restore or an explicitly reviewed forward migration."
    )
