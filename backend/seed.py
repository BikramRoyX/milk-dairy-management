"""Seed a clearly fictional reviewer dataset into an explicitly isolated demo DB only."""
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy.engine import make_url

from app import app
from config import database_settings
from extensions import db
from models import (
    Bill, BillLineItem, Complaint, CustomerAddress, Delivery, DeliveryExec,
    Notification, Order, OrderItem, PaymentTransaction, Product, StockReceipt,
    Subscription, SubscriptionSkip, Supplier, SupplierPurchase,
    SupplierPurchaseItem, User,
)
from routes.auth import hash_password
from services.audit import record_audit
from services.delivery import business_today, make_qr_hash, qr_expiry
from services.inventory import add_stock, adjust_stock


DEMO_PASSWORDS = {
    'admin@example.test': 'DemoAdmin!234',
    'executive1@example.test': 'DemoExec!1234',
    'executive2@example.test': 'DemoExec!2234',
    'customer@example.test': 'DemoCustomer!234',
}


def _verify_demo_target():
    environment = app.config.get('APP_ENV', 'development').lower()
    if environment == 'production':
        raise RuntimeError('Demo seeding is disabled in production.')
    if environment not in ('development', 'staging'):
        raise RuntimeError('Demo seeding is allowed only in local development or staging.')
    if os.getenv('ALLOW_DEMO_SEED', '').strip().lower() != 'true':
        raise RuntimeError('Set ALLOW_DEMO_SEED=true explicitly for an isolated demo database.')

    configured_url = app.config.get('SQLALCHEMY_DATABASE_URI', '')
    explicit_demo_url = os.getenv('DEMO_DATABASE_URL', '').strip()
    if not explicit_demo_url:
        raise RuntimeError('DEMO_DATABASE_URL is required; no demo records were written.')
    demo_url, _options = database_settings(explicit_demo_url)
    if demo_url != configured_url:
        raise RuntimeError('DEMO_DATABASE_URL must exactly match DATABASE_URL; refusing another database.')

    parsed = make_url(demo_url)
    if environment == 'staging' and parsed.get_backend_name() != 'postgresql':
        raise RuntimeError('Hosted demo seeding requires an isolated PostgreSQL staging database.')
    if environment == 'development' and parsed.get_backend_name() != 'sqlite':
        if parsed.host not in ('localhost', '127.0.0.1', '::1'):
            raise RuntimeError('Local demo seeding only permits SQLite or a local database.')


def _add_delivery(subscription, executive, day, status, now):
    pending = status == 'PENDING'
    nonce = 'review-' + str(subscription.sub_id) + '-' + day.isoformat() if pending else None
    expires_at = qr_expiry(day) if pending else None
    delivery = Delivery(
        sub_id=subscription.sub_id,
        exec_id=executive.exec_id,
        scheduled_date=day,
        status=status,
        qr_nonce=nonce,
        qr_expires_at=expires_at,
        exception_reason='Demo exception: customer unavailable' if status == 'FAILED' else None,
        confirmed_at=(now - timedelta(hours=1)) if status == 'DELIVERED' else None,
    )
    db.session.add(delivery)
    db.session.flush()
    if pending:
        delivery.qr_hash = make_qr_hash(
            delivery.delivery_id, subscription.sub_id, day, nonce, expires_at,
            subscription.user_id,
        )
    elif status == 'DELIVERED':
        product = db.session.get(Product, subscription.product_id)
        adjust_stock(
            product, Decimal(subscription.quantity), movement_type='DELIVERY',
            actor_user_id=executive.user_id, reference_type='delivery',
            reference_id=delivery.delivery_id, note='Synthetic reviewer demo delivery',
            idempotency_key=f'review-delivery-{delivery.delivery_id}',
        )
    return delivery


def seed():
    with app.app_context():
        _verify_demo_target()

        # Querying the table verifies migrations ran; seeding never creates schema.
        db.session.execute(db.select(User.user_id).limit(1)).first()
        db.session.rollback()
        reserved_emails = [
            'admin@example.test', 'executive1@example.test', 'executive2@example.test',
            *(f'customer{index}@example.test' for index in range(1, 11)),
        ]
        existing = User.query.filter(User.email.in_(reserved_emails)).first()
        if existing:
            print('Reviewer fixture accounts already exist; no rows changed. Use a fresh demo database to reseed.')
            return False

        now = datetime.now(timezone.utc)
        today = business_today()
        admin = User(
            name='Review Demo Admin', email='admin@example.test',
            password_hash=hash_password(DEMO_PASSWORDS['admin@example.test']), role='ADMIN',
            phone='9000000000', address='Fictional Milkroute demo office', area='Central',
        )
        db.session.add(admin)
        db.session.flush()
        record_audit(admin.user_id, 'demo.seed', 'dataset', 'review', {'synthetic': True})

        executives = []
        for index, area in enumerate(('North', 'South'), 1):
            user = User(
                name=f'Review Demo Executive {index}',
                email=f'executive{index}@example.test',
                password_hash=hash_password(DEMO_PASSWORDS[f'executive{index}@example.test']),
                role='DELIVERY', phone=f'900000000{index}',
                address=f'Fictional {area} demo depot', area=area,
            )
            db.session.add(user)
            db.session.flush()
            executive = DeliveryExec(
                user_id=user.user_id, assigned_area=area,
                vehicle_number=f'DEMO-{index:03d}',
            )
            db.session.add(executive)
            db.session.flush()
            executives.append(executive)

        customers, addresses = [], []
        for index in range(1, 11):
            area = 'North' if index % 2 else 'South'
            customer = User(
                name=f'Review Demo Customer {index}',
                email=f'customer{index}@example.test',
                password_hash=hash_password(DEMO_PASSWORDS['customer@example.test']),
                role='CUSTOMER', phone=f'911000{index:04}',
                address=f'{index} Fictional Demo Street', area=area,
            )
            db.session.add(customer)
            db.session.flush()
            address = CustomerAddress(
                user_id=customer.user_id, label='Demo home', address=customer.address,
                area=area, phone=customer.phone, is_default=True,
            )
            db.session.add(address)
            db.session.flush()
            customers.append(customer)
            addresses.append(address)

        catalog = [
            ('Demo Cow Milk', Decimal('56.00'), 'litre', 'Milk'),
            ('Demo Buffalo Milk', Decimal('68.00'), 'litre', 'Milk'),
            ('Demo Curd', Decimal('45.00'), 'kg', 'Dairy'),
            ('Demo Paneer', Decimal('360.00'), 'kg', 'Dairy'),
            ('Demo Ghee', Decimal('600.00'), 'kg', 'Dairy'),
            ('Demo Butter', Decimal('55.00'), 'packet', 'Dairy'),
        ]
        products = []
        for name, price, unit, category in catalog:
            product = Product(
                name=name, price_per_unit=price, unit=unit, category=category,
                stock_qty=0, reorder_level=20,
            )
            db.session.add(product)
            db.session.flush()
            add_stock(
                product, Decimal('1000'), movement_type='ADJUSTMENT',
                actor_user_id=admin.user_id, reference_type='demo-opening-stock',
                note='Synthetic reviewer demo opening balance',
                idempotency_key=f'review-opening-{product.product_id}',
            )
            products.append(product)

        subscriptions = []
        for index, customer in enumerate(customers):
            status = 'PAUSED' if index == 8 else 'CANCELLED' if index == 9 else 'ACTIVE'
            plan = ('DAILY', 'WEEKLY', 'MONTHLY')[index % 3]
            start_date = today - timedelta(days=7 if plan == 'WEEKLY' else 1)
            if plan == 'MONTHLY':
                start_date = today
            subscription = Subscription(
                user_id=customer.user_id, product_id=products[index % len(products)].product_id,
                quantity=Decimal('1.00'), unit_price=products[index % len(products)].price_per_unit,
                plan_type=plan, status=status, start_date=start_date,
            )
            db.session.add(subscription)
            db.session.flush()
            subscriptions.append(subscription)

        # Mix completed, pending (with a valid, expiring QR), and failed deliveries.
        demo_delivery_states = ('DELIVERED', 'PENDING', 'FAILED', 'DELIVERED',
                                'PENDING', 'DELIVERED', 'PENDING', 'FAILED')
        delivered_counts = [0 for _customer in customers]
        delivered_dates = [[] for _customer in customers]
        for index, subscription in enumerate(subscriptions[:8]):
            _add_delivery(subscription, executives[index % 2], today,
                          demo_delivery_states[index], now)
            if demo_delivery_states[index] == 'DELIVERED':
                delivered_counts[index] += 1
                delivered_dates[index].append(today)
            if index < 3:
                _add_delivery(subscription, executives[index % 2], today - timedelta(days=1),
                              'DELIVERED', now - timedelta(days=1))
                delivered_counts[index] += 1
                delivered_dates[index].append(today - timedelta(days=1))
        db.session.add(SubscriptionSkip(
            sub_id=subscriptions[0].sub_id, skip_date=today + timedelta(days=2),
            reason='Synthetic demo skip example',
        ))

        # Orders are synthetic records; they do not imply inventory deduction or payment collection.
        for index, customer in enumerate(customers[:6]):
            product = products[index % len(products)]
            quantity = Decimal('2.00')
            line_total = product.price_per_unit * quantity
            order = Order(
                user_id=customer.user_id, address_id=addresses[index].address_id,
                idempotency_key=f'review-order-{index + 1}',
                status='CANCELLED' if index == 5 else 'CONFIRMED',
                subtotal=line_total, tax_amount=Decimal('0'), discount_amount=Decimal('0'),
                total_amount=line_total, created_at=now - timedelta(days=index + 1),
            )
            db.session.add(order)
            db.session.flush()
            db.session.add(OrderItem(
                order_id=order.order_id, product_id=product.product_id,
                product_name=product.name, unit=product.unit, quantity=quantity,
                unit_price=product.price_per_unit, line_total=line_total,
            ))

        # One itemized current-month bill per demo customer; statuses cover paid/partial/unpaid.
        bill_number = 0
        for index, customer in enumerate(customers):
            delivered_quantity = Decimal(delivered_counts[index]) * subscriptions[index].quantity
            if delivered_quantity <= 0:
                continue
            product = products[index % len(products)]
            quantity = delivered_quantity
            subtotal = product.price_per_unit * quantity
            paid = subtotal if bill_number == 0 else subtotal / 2 if bill_number == 1 else Decimal('0')
            payment_status = 'PAID' if paid == subtotal else 'PARTIAL' if paid else 'UNPAID'
            bill = Bill(
                user_id=customer.user_id, billing_month=today.month, billing_year=today.year,
                subtotal=subtotal, tax_amount=Decimal('0'), discount_amount=Decimal('0'),
                total_amount=subtotal, amount_paid=paid, payment_status=payment_status,
            )
            db.session.add(bill)
            db.session.flush()
            for service_day in delivered_dates[index]:
                service_quantity = subscriptions[index].quantity
                service_total = product.price_per_unit * service_quantity
                db.session.add(BillLineItem(
                    bill_id=bill.bill_id,
                    description=f'{product.name} · synthetic demo delivery',
                    service_date=service_day, quantity=service_quantity, unit=product.unit,
                    unit_price=product.price_per_unit, line_total=service_total,
                ))
            if paid > 0:
                db.session.add(PaymentTransaction(
                    bill_id=bill.bill_id, received_by_user_id=admin.user_id,
                    idempotency_key=f'review-payment-{bill.bill_id}', amount=paid,
                    method='UPI' if index == 0 else 'CASH',
                    reference=f'DEMO-RECORD-{bill.bill_id:04d}',
                ))
            bill_number += 1

        complaint_states = ('OPEN', 'IN_PROGRESS', 'RESOLVED', 'RESOLVED', 'OPEN')
        for index, status in enumerate(complaint_states):
            resolved = status == 'RESOLVED'
            db.session.add(Complaint(
                user_id=customers[index].user_id,
                assigned_to_user_id=admin.user_id if status != 'OPEN' else None,
                subject=('Delivery timing feedback' if index % 2 == 0 else 'Product quality question'),
                description='Fictional review data. No real customer submitted this complaint.',
                status=status,
                resolution_notes='Demo resolution recorded by the dairy team.' if resolved else None,
                rating=5 if resolved else None,
                created_at=now - timedelta(days=index + 1),
                resolved_at=now - timedelta(days=1) if resolved else None,
            ))

        supplier = Supplier(
            name='Demo Valley Dairy Supply', phone='9000000099',
            address='Fictional supplier address for reviewer data',
        )
        db.session.add(supplier)
        db.session.flush()
        purchase_quantity = Decimal('25.00')
        unit_cost = Decimal('35.00')
        purchase = SupplierPurchase(
            supplier_id=supplier.supplier_id, created_by_user_id=admin.user_id,
            idempotency_key='review-supplier-purchase-1', status='RECEIVED',
            total_cost=purchase_quantity * unit_cost,
        )
        db.session.add(purchase)
        db.session.flush()
        db.session.add(SupplierPurchaseItem(
            purchase_id=purchase.purchase_id, product_id=products[0].product_id,
            quantity=purchase_quantity, unit_cost=unit_cost,
        ))
        db.session.add(StockReceipt(
            product_id=products[0].product_id, supplier_id=supplier.supplier_id,
            purchase_id=purchase.purchase_id, quantity=purchase_quantity, unit_cost=unit_cost,
        ))
        add_stock(
            products[0], purchase_quantity, movement_type='RECEIPT',
            actor_user_id=admin.user_id, reference_type='supplier_purchase',
            reference_id=purchase.purchase_id, note='Synthetic reviewer demo receipt',
            idempotency_key=f'review-purchase-receipt-{purchase.purchase_id}',
        )

        for index, customer in enumerate(customers[:4]):
            db.session.add(Notification(
                user_id=customer.user_id, channel='IN_APP',
                subject='Reviewer demo delivery update',
                message='This is synthetic reviewer data; no real delivery is being arranged.',
                is_read=index % 2 == 0,
            ))
        db.session.add(Notification(
            user_id=admin.user_id, channel='IN_APP', subject='Reviewer demo is ready',
            message='All records in this database are fictional and shared with reviewers.',
        ))
        record_audit(admin.user_id, 'demo.seed.completed', 'dataset', 'review', {
            'synthetic': True, 'customers': len(customers), 'products': len(products),
        })
        db.session.commit()
        print('Seeded fictional reviewer data. Demo credentials are listed in the README.')
        return True


if __name__ == '__main__':
    seed()
