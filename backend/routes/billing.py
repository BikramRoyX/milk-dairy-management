from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from html import escape
from io import BytesIO
from zoneinfo import ZoneInfo

from flask import Blueprint, jsonify, request, send_file
from flask_jwt_extended import get_jwt, get_jwt_identity
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table

from extensions import db
from models import (Bill, BillLineItem, Delivery, Order, OrderItem, PaymentTransaction,
                    Subscription, User)
from services.audit import record_audit
from services.notifications import notify_user
from . import role_required

bp = Blueprint('bills', __name__, url_prefix='/api/bills')
CENT = Decimal('0.01')
BUSINESS_TZ = ZoneInfo('Asia/Kolkata')


def _business_month_utc_bounds(month, year):
    """Return naive UTC bounds for UTC-stored timestamps in an IST billing month."""
    start_local = datetime(year, month, 1, tzinfo=BUSINESS_TZ)
    if month == 12:
        end_local = datetime(year + 1, 1, 1, tzinfo=BUSINESS_TZ)
    else:
        end_local = datetime(year, month + 1, 1, tzinfo=BUSINESS_TZ)
    return (start_local.astimezone(ZoneInfo('UTC')),
            end_local.astimezone(ZoneInfo('UTC')))


def serialize(bill, include_details=True):
    result = {'bill_id': bill.bill_id, 'user_id': bill.user_id,
              'month': bill.billing_month, 'year': bill.billing_year,
              'subtotal': str(bill.subtotal), 'tax_amount': str(bill.tax_amount),
              'discount_amount': str(bill.discount_amount), 'total_amount': str(bill.total_amount),
              'amount_paid': str(bill.amount_paid),
              'outstanding_balance': str(max(Decimal('0'), bill.total_amount - bill.amount_paid)),
              'payment_status': bill.payment_status, 'generated_at': bill.generated_at.isoformat()}
    if include_details:
        result['items'] = [{'line_id': item.line_id, 'description': item.description,
                            'service_date': item.service_date.isoformat() if item.service_date else None,
                            'quantity': str(item.quantity), 'unit': item.unit,
                            'unit_price': str(item.unit_price), 'line_total': str(item.line_total)}
                           for item in bill.items]
        result['payments'] = [{'payment_id': item.payment_id, 'amount': str(item.amount),
                               'method': item.method, 'reference': item.reference,
                               'created_at': item.created_at.isoformat()} for item in bill.payments]
    return result


def generate_bill(user, month, year):
    existing = Bill.query.filter_by(user_id=user.user_id, billing_month=month, billing_year=year).first()
    if existing:
        return None
    lines = []
    delivery_month_start = date(year, month, 1)
    delivery_month_end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    deliveries = Delivery.query.join(Subscription).filter(
        Subscription.user_id == user.user_id, Delivery.status == 'DELIVERED',
        Delivery.scheduled_date >= delivery_month_start,
        Delivery.scheduled_date < delivery_month_end,
    ).order_by(Delivery.scheduled_date, Delivery.delivery_id).all()
    for delivery in deliveries:
        subscription = delivery.subscription
        price = subscription.unit_price or subscription.product.price_per_unit
        amount = (subscription.quantity * price).quantize(CENT, rounding=ROUND_HALF_UP)
        lines.append((subscription.product.name, delivery.scheduled_date, subscription.quantity,
                      subscription.product.unit, price, amount))
    start_utc, end_utc = _business_month_utc_bounds(month, year)
    orders = Order.query.filter(
        Order.user_id == user.user_id, Order.status == 'FULFILLED',
        Order.created_at >= start_utc, Order.created_at < end_utc,
    ).order_by(Order.created_at, Order.order_id).all()
    for order in orders:
        created_at = order.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        service_day = created_at.astimezone(BUSINESS_TZ).date()
        for item in order.items:
            lines.append((f'Order {order.order_id}: {item.product_name}', service_day,
                          item.quantity, item.unit, item.unit_price, item.line_total))
    if not lines:
        return None
    subtotal = sum((line[-1] for line in lines), Decimal('0')).quantize(CENT, rounding=ROUND_HALF_UP)
    tax = Decimal('0.00')
    discount = Decimal('0.00')
    bill = Bill(user_id=user.user_id, billing_month=month, billing_year=year,
                subtotal=subtotal, tax_amount=tax, discount_amount=discount,
                total_amount=subtotal + tax - discount, amount_paid=Decimal('0.00'),
                payment_status='UNPAID')
    savepoint = db.session.begin_nested()
    db.session.add(bill)
    try:
        db.session.flush()
        db.session.add_all([BillLineItem(bill_id=bill.bill_id, description=description,
                                         service_date=service_date, quantity=quantity, unit=unit,
                                         unit_price=price, line_total=amount)
                            for description, service_date, quantity, unit, price, amount in lines])
        db.session.flush()
        savepoint.commit()
        notify_user(user, 'Invoice ready',
                    f'Invoice for {month:02d}/{year} is ready. Amount due: '
                    f'₹{bill.total_amount:.2f}.')
        return bill
    except IntegrityError:
        savepoint.rollback()
        return None


@bp.post('/generate')
@role_required('ADMIN')
def generate():
    data = request.get_json(silent=True) or {}
    try:
        month, year = int(data.get('month', 0)), int(data.get('year', 0))
    except (TypeError, ValueError):
        return jsonify(error='Invalid month or year'), 400
    if not 1 <= month <= 12 or not 2000 <= year <= 9998:
        return jsonify(error='Invalid month or year'), 400
    count = 0
    for user in User.query.filter_by(role='CUSTOMER', is_active=True).order_by(User.user_id).all():
        bill = generate_bill(user, month, year)
        if bill:
            count += 1
    db.session.commit()
    return jsonify(message='Bills generated', count=count)


@bp.get('/mine')
@role_required('CUSTOMER')
def mine():
    bills = Bill.query.filter_by(user_id=int(get_jwt_identity())).order_by(
        Bill.billing_year.desc(), Bill.billing_month.desc()).limit(120).all()
    return jsonify([serialize(bill) for bill in bills])


@bp.get('/')
@role_required('ADMIN')
def listing():
    try:
        page = max(1, int(request.args.get('page', 1)))
        per_page = min(100, max(1, int(request.args.get('per_page', 25))))
    except (TypeError, ValueError):
        return jsonify(error='Invalid pagination values'), 400
    result = Bill.query.order_by(Bill.generated_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify(items=[serialize(bill, include_details=False) for bill in result.items],
                   page=page, per_page=per_page, total=result.total, pages=result.pages)


@bp.get('/<int:bill_id>')
@role_required('ADMIN', 'CUSTOMER')
def get_bill(bill_id):
    bill = db.get_or_404(Bill, bill_id)
    if get_jwt().get('role') == 'CUSTOMER' and bill.user_id != int(get_jwt_identity()):
        return jsonify(error='Forbidden'), 403
    return jsonify(serialize(bill))


@bp.get('/payments/mine')
@role_required('CUSTOMER')
def payment_history():
    rows = PaymentTransaction.query.join(Bill).filter(Bill.user_id == int(get_jwt_identity())).order_by(
        PaymentTransaction.created_at.desc()).limit(250).all()
    return jsonify([{'payment_id': row.payment_id, 'bill_id': row.bill_id,
                     'amount': str(row.amount), 'method': row.method,
                     'reference': row.reference, 'created_at': row.created_at.isoformat()} for row in rows])


@bp.get('/<int:bill_id>/pdf')
@role_required('ADMIN', 'CUSTOMER')
def pdf(bill_id):
    bill = db.get_or_404(Bill, bill_id)
    if get_jwt().get('role') == 'CUSTOMER' and bill.user_id != int(get_jwt_identity()):
        return jsonify(error='Forbidden'), 403
    user = db.session.get(User, bill.user_id)
    styles = getSampleStyleSheet()
    rows = [['Date', 'Description', 'Qty', 'Rate', 'Amount']]
    for item in bill.items:
        rows.append([item.service_date.isoformat() if item.service_date else '',
                     escape(item.description), str(item.quantity), str(item.unit_price), str(item.line_total)])
    buffer = BytesIO()
    story = [Paragraph('Milk Dairy Management and Home Delivery System', styles['Title']),
             Paragraph(f'Invoice {bill.bill_id} — {bill.billing_month:02d}/{bill.billing_year}', styles['Heading2']),
             Paragraph(f'Customer: {escape(user.name)} — {escape(user.address)}', styles['Normal']),
             Spacer(1, 12), Table(rows, repeatRows=1), Spacer(1, 12),
             Paragraph(f'Subtotal: Rs {bill.subtotal}', styles['Normal']),
             Paragraph(f'Tax: Rs {bill.tax_amount} · Discount: Rs {bill.discount_amount}', styles['Normal']),
             Paragraph(f'Total: Rs {bill.total_amount} · Paid: Rs {bill.amount_paid} · '
                       f'Outstanding: Rs {max(Decimal("0"), bill.total_amount - bill.amount_paid)}',
                       styles['Heading2']),
             Paragraph(f'Payment status: {escape(bill.payment_status)}. Payment records shown here '
                       'are entered by the dairy and do not process an online payment.', styles['Normal'])]
    SimpleDocTemplate(buffer, pagesize=A4).build(story)
    buffer.seek(0)
    return send_file(buffer, mimetype='application/pdf', as_attachment=True,
                     download_name=f'invoice-{bill.bill_id}.pdf')


@bp.post('/<int:bill_id>/payment')
@role_required('ADMIN')
def payment(bill_id):
    data = request.get_json(silent=True) or {}
    key = (request.headers.get('Idempotency-Key') or '').strip()
    if not key or len(key) > 80:
        return jsonify(error='Idempotency-Key header is required and must be at most 80 characters'), 400
    previous = PaymentTransaction.query.filter_by(bill_id=bill_id, idempotency_key=key).first()
    if previous:
        return jsonify({**serialize(db.session.get(Bill, bill_id)), 'idempotent_replay': True}), 200
    try:
        amount = Decimal(str(data.get('amount')))
    except (InvalidOperation, TypeError):
        return jsonify(error='Invalid amount'), 400
    if not amount.is_finite() or amount <= 0 or amount.as_tuple().exponent < -2:
        return jsonify(error='Amount must be positive with at most two decimals'), 400
    bill = db.session.scalar(select(Bill).where(Bill.bill_id == bill_id).with_for_update())
    if not bill:
        return jsonify(error='Bill not found'), 404
    outstanding = bill.total_amount - bill.amount_paid
    if amount > outstanding:
        return jsonify(error='Payment exceeds the outstanding balance'), 409
    method = data.get('method', 'CASH')
    if method not in ('CASH', 'UPI', 'BANK_TRANSFER', 'CARD', 'OTHER'):
        return jsonify(error='Invalid payment method'), 400
    transaction = PaymentTransaction(
        bill_id=bill.bill_id, received_by_user_id=int(get_jwt_identity()), idempotency_key=key,
        amount=amount, method=method,
        reference=str(data.get('reference', '')).strip()[:120] or None,
    )
    bill.amount_paid += amount
    bill.payment_status = 'PAID' if bill.amount_paid == bill.total_amount else 'PARTIAL'
    db.session.add(transaction)
    outstanding_after = bill.total_amount - bill.amount_paid
    notify_user(bill.user, 'Payment record updated',
                f'Dairy staff recorded a payment of ₹{amount:.2f}. Outstanding balance: '
                f'₹{outstanding_after:.2f}. This record does not process an online payment.')
    record_audit(int(get_jwt_identity()), 'billing.payment', 'bill', bill_id,
                 {'payment_idempotency_key': key, 'amount': str(amount)})
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        bill = db.session.get(Bill, bill_id)
        previous = PaymentTransaction.query.filter_by(bill_id=bill_id, idempotency_key=key).first()
        if previous:
            return jsonify({**serialize(bill), 'idempotent_replay': True}), 200
        return jsonify(error='Payment could not be recorded'), 409
    return jsonify(serialize(bill))
