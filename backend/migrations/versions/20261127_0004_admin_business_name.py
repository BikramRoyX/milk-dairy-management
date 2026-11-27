"""Store a business name for administrator accounts.

Revision ID: 20261127_0004
Revises: 20261121_0003
Create Date: 2026-11-27
"""
from alembic import op
import sqlalchemy as sa


revision = '20261127_0004'
down_revision = '20261121_0003'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('users', sa.Column('business_name', sa.String(length=120), nullable=True))


def downgrade():
    op.drop_column('users', 'business_name')
