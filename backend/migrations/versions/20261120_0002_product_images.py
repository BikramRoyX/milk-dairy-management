"""Add product descriptions and image URLs.

Revision ID: 20261120_0002
Revises: 20261118_0001
Create Date: 2026-11-20
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision = '20261120_0002'
down_revision = '20261118_0001'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    columns = {col['name'] for col in inspect(bind).get_columns('products')}
    if 'description' not in columns:
        op.add_column('products', sa.Column('description', sa.String(length=500), nullable=True))
    if 'image_url' not in columns:
        op.add_column('products', sa.Column('image_url', sa.String(length=500), nullable=True))


def downgrade():
    bind = op.get_bind()
    columns = {col['name'] for col in inspect(bind).get_columns('products')}
    if 'image_url' in columns:
        op.drop_column('products', 'image_url')
    if 'description' in columns:
        op.drop_column('products', 'description')
