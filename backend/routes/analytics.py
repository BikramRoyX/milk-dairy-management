from flask import Blueprint, jsonify
from sqlalchemy import func
from extensions import db
from models import Bill, Delivery, Subscription, Product, User, Complaint
from . import role_required

bp = Blueprint('analytics', __name__, url_prefix='/api/analytics')


@bp.get('/summary')
@role_required('ADMIN')
def summary():
    billed, collected = db.session.query(
        func.coalesce(func.sum(Bill.total_amount), 0),
        func.coalesce(func.sum(Bill.amount_paid), 0)).one()
    counts = dict(db.session.query(Delivery.status, func.count()).group_by(Delivery.status).all())
    done = counts.get('DELIVERED', 0)
    attempted = done + counts.get('FAILED', 0)
    sales_value = Subscription.quantity * Product.price_per_unit
    product_rows = (db.session.query(Product.name, func.sum(sales_value))
                    .select_from(Delivery).join(Subscription).join(Product)
                    .filter(Delivery.status == 'DELIVERED').group_by(Product.name).all())
    area_rows = (db.session.query(User.area, func.sum(sales_value))
                 .select_from(Delivery).join(Subscription).join(Product)
                 .join(User, User.user_id == Subscription.user_id)
                 .filter(Delivery.status == 'DELIVERED').group_by(User.area).all())
    # Avoid dialect-specific strftime/date formatting; group timestamps in Python for MySQL/SQLite parity.
    customer_dates = (db.session.query(User.created_at)
                      .filter(User.role == 'CUSTOMER').all())
    growth = {}
    for (created_at,) in customer_dates:
        key = created_at.strftime('%Y-%m')
        growth[key] = growth.get(key, 0) + 1
    rating = db.session.query(func.avg(Complaint.rating)).scalar()
    low_stock = Product.query.filter(Product.is_active.is_(True),
                                     Product.stock_qty <= Product.reorder_level).count()
    pending_bills = Bill.query.filter(Bill.payment_status != 'PAID').count()
    return jsonify(revenue_billed=str(billed), revenue_collected=str(collected),
                   delivery_success_rate=round(100 * done / attempted, 1) if attempted else 0,
                   deliveries_today=Delivery.query.filter(Delivery.scheduled_date == db.func.current_date()).count(),
                   deliveries_delivered=done, deliveries_pending=counts.get('PENDING', 0),
                   active_subscriptions=Subscription.query.filter_by(status='ACTIVE').count(),
                   total_customers=User.query.filter_by(role='CUSTOMER').count(),
                   low_stock_count=low_stock, pending_bills=pending_bills,
                   average_rating=float(rating) if rating is not None else None,
                   sales_by_product=[{'label': n, 'value': float(v or 0)} for n, v in product_rows],
                   sales_by_area=[{'label': n, 'value': float(v or 0)} for n, v in area_rows],
                   customer_growth=[{'label': k, 'value': v} for k, v in sorted(growth.items())])
