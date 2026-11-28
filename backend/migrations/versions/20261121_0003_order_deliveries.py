"""Connect one-time order items to assigned deliveries.

Revision ID: 20261121_0003
Revises: 20261120_0002
Create Date: 2026-11-21
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision = '20261121_0003'
down_revision = '20261120_0002'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    columns = {col['name']: col for col in inspector.get_columns('deliveries')}
    if not columns['sub_id']['nullable']:
        op.alter_column('deliveries', 'sub_id', existing_type=sa.Integer(),
                        existing_nullable=False, nullable=True)
    if 'order_item_id' not in columns:
        op.add_column('deliveries', sa.Column('order_item_id', sa.Integer(), nullable=True))
    has_fk = any(
        fk.get('constrained_columns') == ['order_item_id'] and fk.get('referred_table') == 'order_items'
        for fk in inspector.get_foreign_keys('deliveries')
    )
    if not has_fk:
        op.create_foreign_key('fk_deliveries_order_item', 'deliveries', 'order_items',
                              ['order_item_id'], ['item_id'])
    has_uq = any(
        uq.get('column_names') == ['order_item_id']
        for uq in inspector.get_unique_constraints('deliveries')
    ) or any(
        ix.get('unique') and ix.get('column_names') == ['order_item_id']
        for ix in inspector.get_indexes('deliveries')
    )
    if not has_uq:
        op.create_unique_constraint('uq_delivery_order_item', 'deliveries', ['order_item_id'])
    has_ck = any(
        ck.get('name') == 'ck_delivery_exactly_one_source'
        for ck in inspector.get_check_constraints('deliveries')
    )
    if not has_ck:
        op.create_check_constraint(
            'ck_delivery_exactly_one_source', 'deliveries',
            '(sub_id IS NOT NULL AND order_item_id IS NULL) OR '
            '(sub_id IS NULL AND order_item_id IS NOT NULL)',
        )


def downgrade():
    bind = op.get_bind()
    order_deliveries = bind.execute(sa.text(
        'SELECT COUNT(*) FROM deliveries WHERE order_item_id IS NOT NULL'
    )).scalar_one()
    if order_deliveries:
        raise RuntimeError('Cannot downgrade while order deliveries exist; use a reviewed data migration.')
    op.drop_constraint('ck_delivery_exactly_one_source', 'deliveries', type_='check')
    op.drop_constraint('uq_delivery_order_item', 'deliveries', type_='unique')
    op.drop_constraint('fk_deliveries_order_item', 'deliveries', type_='foreignkey')
    op.drop_column('deliveries', 'order_item_id')
    op.alter_column('deliveries', 'sub_id', existing_type=sa.Integer(),
                    existing_nullable=True, nullable=False)
