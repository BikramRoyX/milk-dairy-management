"""Add product descriptions and image URLs.

Revision ID: 20261120_0002
Revises: 20261118_0001
Create Date: 2026-11-20
"""
from alembic import op
import sqlalchemy as sa


revision = '20261120_0002'
down_revision = '20261118_0001'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('products', sa.Column('description', sa.String(length=500), nullable=True))
    op.add_column('products', sa.Column('image_url', sa.String(length=500), nullable=True))


def downgrade():
    op.drop_column('products', 'image_url')
    op.drop_column('products', 'description')
