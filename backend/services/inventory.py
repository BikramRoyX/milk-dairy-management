from sqlalchemy import select

from extensions import db
from models import Product, StockMovement, User
from services.audit import record_audit
from services.notifications import notify_user

def notify_admins(message):
    for user in User.query.filter_by(role='ADMIN', is_active=True).all():
        notify_user(user, 'Low inventory', message)


def adjust_stock(product, qty, movement_type='DELIVERY', actor_user_id=None,
                 reference_type=None, reference_id=None, note=None, idempotency_key=None):
    """Deduct stock and record its ledger row in the caller's transaction."""
    if qty <= 0:
        raise ValueError('Quantity must be positive')
    if getattr(product, 'product_id', None):
        product = db.session.scalar(
            select(Product).where(Product.product_id == product.product_id).with_for_update()
            .execution_options(populate_existing=True)
        )
    if product is None or product.stock_qty < qty:
        raise ValueError('Insufficient stock')
    product.stock_qty -= qty
    if getattr(product, 'product_id', None):
        db.session.add(StockMovement(
            product_id=product.product_id, actor_user_id=actor_user_id,
            movement_type=movement_type, quantity_delta=-qty, stock_after=product.stock_qty,
            reference_type=reference_type, reference_id=reference_id, note=note,
            idempotency_key=idempotency_key,
        ))
        if product.stock_qty <= product.reorder_level:
            notify_admins(f'Low stock: {product.name} ({product.stock_qty} {product.unit})')
    record_audit(actor_user_id, 'stock.deduct', 'product', getattr(product, 'product_id', None),
                 {'quantity': str(qty), 'movement_type': movement_type})
    return product


def add_stock(product, qty, movement_type='RESTOCK', actor_user_id=None,
              reference_type=None, reference_id=None, note=None, idempotency_key=None):
    if qty <= 0:
        raise ValueError('Quantity must be positive')
    if getattr(product, 'product_id', None):
        product = db.session.scalar(
            select(Product).where(Product.product_id == product.product_id).with_for_update()
            .execution_options(populate_existing=True)
        )
    if product is None:
        raise ValueError('Product not found')
    product.stock_qty += qty
    db.session.add(StockMovement(
        product_id=product.product_id, actor_user_id=actor_user_id,
        movement_type=movement_type, quantity_delta=qty, stock_after=product.stock_qty,
        reference_type=reference_type, reference_id=reference_id, note=note,
        idempotency_key=idempotency_key,
    ))
    record_audit(actor_user_id, 'stock.add', 'product', product.product_id,
                 {'quantity': str(qty), 'movement_type': movement_type})
    return product
