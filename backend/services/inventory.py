from models import User,Notification
from extensions import db

def notify_admins(message):
    for user in User.query.filter_by(role='ADMIN').all():db.session.add(Notification(user_id=user.user_id,channel='IN_APP',message=message))
def adjust_stock(product,qty):
    if product.stock_qty<qty:raise ValueError('Insufficient stock')
    product.stock_qty-=qty
    if product.stock_qty<=product.reorder_level:notify_admins(f'Low stock: {product.name} ({product.stock_qty} {product.unit})')
