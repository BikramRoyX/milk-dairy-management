from datetime import date
from decimal import Decimal, InvalidOperation
from io import BytesIO
from flask import Blueprint, request, jsonify, send_file
from flask_jwt_extended import get_jwt_identity, get_jwt
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from extensions import db
from models import Bill, User, Delivery, Subscription, InvoiceItem, Payment
from . import role_required

bp = Blueprint('bills', __name__, url_prefix='/api/bills')
CENT = Decimal('0.01')


def serialize(b):
    return dict(bill_id=b.bill_id, month=b.billing_month, year=b.billing_year,
                total_amount=str(b.total_amount), amount_paid=str(b.amount_paid),
                balance=str(b.total_amount - b.amount_paid), payment_status=b.payment_status,
                items=[dict(item_id=i.item_id, delivery_id=i.delivery_id,
                            date=i.delivery_date.isoformat(), product=i.product_name,
                            quantity=str(i.quantity), unit=i.unit, unit_price=str(i.unit_price),
                            line_total=str(i.line_total)) for i in b.items],
                payments=[dict(payment_id=p.payment_id, amount=str(p.amount), method=p.method,
                               reference=p.reference, created_at=p.created_at.isoformat()) for p in b.payments])


def generate_bill(user, month, year):
    existing = Bill.query.filter_by(user_id=user.user_id, billing_month=month, billing_year=year).first()
    if existing:
        return None
    start = date(year, month, 1)
    end = date(year + (month == 12), 1 if month == 12 else month + 1, 1)
    rows = (Delivery.query.join(Subscription)
            .filter(Subscription.user_id == user.user_id, Delivery.status == 'DELIVERED',
                    Delivery.scheduled_date >= start, Delivery.scheduled_date < end)
            .order_by(Delivery.scheduled_date, Delivery.delivery_id).all())
    lines = []
    total = Decimal('0.00')
    for delivery in rows:
        product = delivery.subscription.product
        quantity = Decimal(delivery.subscription.quantity)
        unit_price = Decimal(product.price_per_unit)
        line_total = (quantity * unit_price).quantize(CENT)
        total += line_total
        lines.append(InvoiceItem(delivery_id=delivery.delivery_id, delivery_date=delivery.scheduled_date,
                                 product_name=product.name, quantity=quantity, unit=product.unit,
                                 unit_price=unit_price, line_total=line_total))
    bill = Bill(user_id=user.user_id, billing_month=month, billing_year=year,
                total_amount=total.quantize(CENT))
    bill.items.extend(lines)
    db.session.add(bill)
    db.session.flush()
    return bill


def _invoice_pdf(bill):
    buf = BytesIO()
    styles = getSampleStyleSheet()
    rows = [['Date', 'Product', 'Quantity', 'Unit price', 'Amount']]
    rows.extend([[i.delivery_date.isoformat(), i.product_name, f'{i.quantity} {i.unit}',
                  f'Rs. {i.unit_price}', f'Rs. {i.line_total}'] for i in bill.items])
    rows.append(['', '', '', 'Total', f'Rs. {bill.total_amount}'])
    rows.append(['', '', '', 'Paid', f'Rs. {bill.amount_paid}'])
    rows.append(['', '', '', 'Balance', f'Rs. {bill.total_amount - bill.amount_paid}'])
    story = [Paragraph(f'DairyFlow invoice #{bill.bill_id}', styles['Title']),
             Paragraph(f'Customer: {bill.user.name} | {bill.user.address}', styles['Normal']),
             Paragraph(f'Billing period: {bill.billing_month:02d}/{bill.billing_year}', styles['Normal']),
             Spacer(1, 16), Table(rows, repeatRows=1)]
    SimpleDocTemplate(buf, pagesize=A4).build(story)
    buf.seek(0)
    return buf


@bp.post('/generate')
@role_required('ADMIN')
def generate():
    d = request.get_json(silent=True) or {}
    try:
        month, year = int(d.get('month', 0)), int(d.get('year', 0))
    except (ValueError, TypeError):
        return jsonify(error='Invalid month or year'), 400
    if not (1 <= month <= 12 and 2020 <= year <= 9998):
        return jsonify(error='Invalid month or year'), 400
    count = 0
    try:
        for user in User.query.filter_by(role='CUSTOMER').all():
            if generate_bill(user, month, year):
                count += 1
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return jsonify(message='Bills generated', count=count)


@bp.get('/mine')
@role_required('CUSTOMER')
def mine():
    return jsonify([serialize(b) for b in Bill.query.filter_by(user_id=int(get_jwt_identity()))
                    .order_by(Bill.billing_year.desc(), Bill.billing_month.desc()).all()])


@bp.get('/')
@role_required('ADMIN')
def listing():
    return jsonify([serialize(b) for b in Bill.query.order_by(Bill.generated_at.desc()).all()])


@bp.get('/<int:bill_id>/pdf')
@role_required('ADMIN', 'CUSTOMER')
def pdf(bill_id):
    bill = db.get_or_404(Bill, bill_id)
    if get_jwt().get('role') == 'CUSTOMER' and bill.user_id != int(get_jwt_identity()):
        return jsonify(error='Forbidden'), 403
    return send_file(_invoice_pdf(bill), mimetype='application/pdf',
                     download_name=f'invoice_{bill.bill_id}.pdf')


@bp.post('/<int:bill_id>/payment')
@role_required('ADMIN')
def payment(bill_id):
    bill = db.session.execute(db.select(Bill).where(Bill.bill_id == bill_id).with_for_update()).scalar_one_or_none()
    if not bill:
        return jsonify(error='Bill not found'), 404
    data = request.get_json(silent=True) or {}
    try:
        amount = Decimal(str(data.get('amount'))).quantize(CENT)
    except (InvalidOperation, TypeError, ValueError):
        return jsonify(error='Invalid amount'), 400
    balance = Decimal(bill.total_amount) - Decimal(bill.amount_paid)
    if amount <= 0 or amount > balance:
        return jsonify(error='Payment must be positive and no greater than the outstanding balance'), 400
    payment_row = Payment(bill_id=bill.bill_id, amount=amount,
                          method=str(data.get('method', 'CASH')).strip().upper()[:40] or 'CASH',
                          reference=(str(data['reference']).strip()[:100] if data.get('reference') else None),
                          recorded_by=int(get_jwt_identity()))
    db.session.add(payment_row)
    bill.amount_paid = Decimal(bill.amount_paid) + amount
    bill.payment_status = 'PAID' if bill.amount_paid >= bill.total_amount else 'PARTIAL'
    db.session.commit()
    return jsonify(serialize(bill))


@bp.get('/<int:bill_id>/payments')
@role_required('ADMIN', 'CUSTOMER')
def payment_history(bill_id):
    bill = db.get_or_404(Bill, bill_id)
    if get_jwt().get('role') == 'CUSTOMER' and bill.user_id != int(get_jwt_identity()):
        return jsonify(error='Forbidden'), 403
    return jsonify([dict(payment_id=p.payment_id, amount=str(p.amount), method=p.method,
                         reference=p.reference, created_at=p.created_at.isoformat()) for p in bill.payments])
