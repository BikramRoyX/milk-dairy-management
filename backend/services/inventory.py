from decimal import Decimal
from extensions import db
from models import User, Notification, StockMovement


def notify_admins(message):
    for user in User.query.filter_by(role='ADMIN').all():
        db.session.add(Notification(user_id=user.user_id, channel='IN_APP', message=message))


def adjust_stock(product, qty, *, reason='DELIVERY', reference_id=None, actor_id=None):
    qty = Decimal(str(qty))
    if qty <= 0:
        raise ValueError('Stock deduction quantity must be positive')
    if product.stock_qty < qty:
        raise ValueError('Insufficient stock')
    product.stock_qty -= qty
    db.session.add(StockMovement(product_id=product.product_id, quantity_change=-qty,
                                 quantity_after=product.stock_qty, reason=reason,
                                 reference_id=reference_id, created_by=actor_id))
    if product.stock_qty <= product.reorder_level:
        notify_admins(f'Low stock: {product.name} ({product.stock_qty} {product.unit})')
    # The caller commits stock, movement, and delivery state together in one transaction.
    return product.stock_qty
