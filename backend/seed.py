"""Seed fictional reviewer records into an explicitly isolated, pre-migrated database."""
import os
import secrets
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

load_dotenv()


from app import app, create_app
from config import normalize_database_url


def _verify_demo_target(target_app=None):
    target_app = target_app or app
    environment = str(target_app.config.get("APP_ENV", "development")).strip().lower()
    if environment == "production":
        raise RuntimeError("Demo seeding is disabled in production.")
    if environment not in {"development", "staging"}:
        raise RuntimeError("Demo seeding is allowed only for local development or staging.")
    if os.getenv("ALLOW_DEMO_SEED", "").strip().lower() != "true":
        raise RuntimeError("Set ALLOW_DEMO_SEED=true explicitly for an isolated demo database.")

    configured_url = target_app.config.get("SQLALCHEMY_DATABASE_URI", "")
    demo_url = os.getenv("DEMO_DATABASE_URL", "").strip()
    if not configured_url or not demo_url:
        raise RuntimeError("DATABASE_URL and DEMO_DATABASE_URL are required; no demo records were written.")
    configured_url = normalize_database_url(configured_url, environment)
    demo_url = normalize_database_url(demo_url, environment)
    if configured_url != demo_url:
        raise RuntimeError("DEMO_DATABASE_URL must exactly match DATABASE_URL; refusing another database.")

    try:
        url = make_url(demo_url)
    except Exception as error:
        raise RuntimeError("DATABASE_URL is invalid; refusing to seed.") from error
    backend = url.get_backend_name()
    if backend == "sqlite":
        if environment == "staging" and ":memory:" in demo_url:
            raise RuntimeError("Staging demo data requires a persistent isolated database.")
    elif backend == "mysql":
        if environment == "development" and url.host not in {"localhost", "127.0.0.1", "::1"}:
            raise RuntimeError("Development seeding only permits a local MySQL database.")
        if environment == "staging" and os.getenv("DB_SSL_ENABLED", "true").lower() != "true":
            raise RuntimeError("Staging MySQL demo seeding requires DB_SSL_ENABLED=true.")
    else:
        raise RuntimeError("This version of the seed script supports SQLite or MySQL only.")


def validate_seed_environment():
    """Keep validation callable for scripts; imports themselves must be side-effect free."""
    _verify_demo_target()


from extensions import db
from models import (
    AuditLog, Bill, BillLineItem, Complaint, CustomerAddress, Delivery, DeliveryExec,
    Notification, Order, OrderItem, PaymentTransaction, Product, StockMovement,
    StockReceipt, Subscription, SubscriptionSkip, Supplier, SupplierPurchase,
    SupplierPurchaseItem, User,
)
from routes.auth import hash_password
from services.delivery import make_qr_hash, qr_expiry
from sqlalchemy import func, inspect, select


PASSWORDS = {
    "admin@example.test": "DemoAdmin!234",
    "executive1@example.test": "DemoExec!1234",
    "executive2@example.test": "DemoExec!2234",
    **{f"customer{i}@example.test": "DemoCustomer!234" for i in range(1, 11)},
}
_seed_app = None


def ensure_schema_and_empty_database():
    tables = set(inspect(db.engine).get_table_names())
    expected = {table.name for table in db.metadata.sorted_tables}
    missing = sorted(expected - tables)
    if missing:
        raise SystemExit("Schema is missing; apply backend/schema.sql first. This script never creates tables. Missing: " + ", ".join(missing))
    if User.query.filter_by(email="admin@example.test").first():
        print("Demo accounts already exist; no changes made.")
        return False
    occupied = [
        table.name for table in db.metadata.sorted_tables
        if db.session.execute(select(func.count()).select_from(table)).scalar_one()
    ]
    if occupied:
        raise SystemExit("Refusing to seed a non-empty database. Use a dedicated empty demo database.")
    return True


def seed():
    global _seed_app
    _seed_app = create_app()
    with _seed_app.app_context():
        _verify_demo_target(_seed_app)
        if not ensure_schema_and_empty_database():
            return
        today = date.today()
        yesterday, tomorrow = today - timedelta(days=1), today + timedelta(days=1)
        areas = ["North", "South"]

        admin = User(
            name="Demo Admin", email="admin@example.test",
            password_hash=hash_password(PASSWORDS["admin@example.test"]), role="ADMIN",
            phone="9000000000", address="Fictional Milkroute demo office", area="Central",
        )
        db.session.add(admin)
        db.session.flush()

        executives = []
        for index, area in enumerate(areas, 1):
            user = User(
                name=f"Demo Executive {index}", email=f"executive{index}@example.test",
                password_hash=hash_password(PASSWORDS[f"executive{index}@example.test"]),
                role="DELIVERY", phone=f"900000000{index}", address=f"Fictional {area} depot", area=area,
            )
            db.session.add(user)
            db.session.flush()
            executive = DeliveryExec(user_id=user.user_id, assigned_area=area, vehicle_number=f"DEMO-{index:03}")
            db.session.add(executive)
            executives.append(executive)

        customers, addresses = [], []
        for index in range(1, 11):
            area = areas[(index - 1) % 2]
            address_text = f"{index} Fictional Example Street, {area}"
            customer = User(
                name=f"Demo Customer {index}", email=f"customer{index}@example.test",
                password_hash=hash_password(PASSWORDS[f"customer{index}@example.test"]),
                role="CUSTOMER", phone=f"911000{index:04}", address=address_text, area=area,
            )
            db.session.add(customer)
            db.session.flush()
            address = CustomerAddress(
                user_id=customer.user_id, label="Home", address=address_text,
                area=area, phone=customer.phone, is_default=True,
            )
            db.session.add(address)
            customers.append(customer)
            addresses.append(address)

        products = []
        for name, price, unit, category, opening_stock in [
            ("Cow Milk", "56.00", "litre", "Milk", "120.00"),
            ("Buffalo Milk", "68.00", "litre", "Milk", "80.00"),
            ("Curd", "45.00", "kg", "Dairy", "60.00"),
            ("Paneer", "360.00", "kg", "Dairy", "35.00"),
            ("Ghee", "600.00", "kg", "Dairy", "25.00"),
            ("Butter", "55.00", "packet", "Dairy", "50.00"),
        ]:
            qty = Decimal(opening_stock)
            product = Product(
                name=name, price_per_unit=Decimal(price), unit=unit, category=category,
                stock_qty=qty, reorder_level=Decimal("10.00"),
            )
            db.session.add(product)
            db.session.flush()
            products.append(product)
            db.session.add(StockMovement(
                product_id=product.product_id, actor_user_id=admin.user_id,
                movement_type="ADJUSTMENT", quantity_delta=qty, stock_after=qty,
                reference_type="demo_seed", note="Fictional reviewer opening stock",
                idempotency_key=f"demo-opening-{product.product_id}",
            ))

        supplier = Supplier(name="Example Dairy Supplier", phone="9000012345", address="Fictional supplier address")
        db.session.add(supplier)
        db.session.flush()
        purchase = SupplierPurchase(
            supplier_id=supplier.supplier_id, created_by_user_id=admin.user_id,
            idempotency_key="demo-supplier-purchase-001", status="RECEIVED",
            total_cost=Decimal("1120.00"),
        )
        db.session.add(purchase)
        db.session.flush()
        db.session.add(SupplierPurchaseItem(
            purchase_id=purchase.purchase_id, product_id=products[0].product_id,
            quantity=Decimal("20.00"), unit_cost=Decimal("56.00"),
        ))
        products[0].stock_qty += Decimal("20.00")
        db.session.add(StockReceipt(
            product_id=products[0].product_id, supplier_id=supplier.supplier_id,
            purchase_id=purchase.purchase_id, quantity=Decimal("20.00"), unit_cost=Decimal("56.00"),
        ))
        db.session.add(StockMovement(
            product_id=products[0].product_id, actor_user_id=admin.user_id,
            movement_type="RECEIPT", quantity_delta=Decimal("20.00"),
            stock_after=products[0].stock_qty, reference_type="supplier_purchase",
            reference_id=purchase.purchase_id, note="Fictional demo supplier receipt",
            idempotency_key="demo-receipt-001",
        ))

        active = []
        for index, customer in enumerate(customers):
            status = "PAUSED" if index == 8 else "CANCELLED" if index == 9 else "ACTIVE"
            product = products[index % len(products)]
            subscription = Subscription(
                user_id=customer.user_id, product_id=product.product_id,
                quantity=Decimal("1.00"), unit_price=product.price_per_unit,
                plan_type="WEEKLY" if index % 3 == 1 else "DAILY", status=status,
                start_date=today - timedelta(days=28 if index % 3 == 1 else 30),
                end_date=today - timedelta(days=1) if status == "CANCELLED" else None,
            )
            db.session.add(subscription)
            db.session.flush()
            if status == "ACTIVE":
                active.append((index, customer, product, subscription))
            if index == 2:
                skipped_date = tomorrow + timedelta(days=2)
                db.session.add(SubscriptionSkip(
                    sub_id=subscription.sub_id, skip_date=skipped_date, reason="Reviewer example skip",
                ))
                db.session.add(Delivery(
                    sub_id=subscription.sub_id, exec_id=executives[index % 2].exec_id,
                    scheduled_date=skipped_date, status="SKIPPED",
                ))

        delivered_records = {}
        for index, customer, product, subscription in active:
            executive = executives[index % 2]
            delivered = Delivery(
                sub_id=subscription.sub_id, exec_id=executive.exec_id,
                scheduled_date=yesterday, status="DELIVERED", confirmed_at=datetime.utcnow(),
            )
            pending = Delivery(
                sub_id=subscription.sub_id, exec_id=executive.exec_id,
                scheduled_date=today, status="PENDING",
                qr_nonce=secrets.token_urlsafe(18), qr_expires_at=qr_expiry(today),
            )
            db.session.add_all([delivered, pending])
            db.session.flush()
            delivered.qr_hash = make_qr_hash(delivered.delivery_id, subscription.sub_id, yesterday)
            pending.qr_hash = make_qr_hash(
                pending.delivery_id, subscription.sub_id, today, pending.qr_nonce,
                pending.qr_expires_at, customer.user_id,
            )
            if index == 0:
                db.session.add(Delivery(
                    sub_id=subscription.sub_id, exec_id=executive.exec_id,
                    scheduled_date=today - timedelta(days=2), status="FAILED",
                    exception_reason="Fictional example: customer unavailable",
                ))
            delivered_records[customer.user_id] = (delivered, product, subscription)
            product.stock_qty -= subscription.quantity
            db.session.add(StockMovement(
                product_id=product.product_id, actor_user_id=admin.user_id,
                movement_type="DELIVERY", quantity_delta=-subscription.quantity,
                stock_after=product.stock_qty, reference_type="delivery",
                reference_id=delivered.delivery_id, note="Fictional subscription delivery",
                idempotency_key=f"demo-delivery-{delivered.delivery_id}",
            ))

        for index, customer in enumerate(customers[:4]):
            product = products[index]
            order = Order(
                user_id=customer.user_id, address_id=addresses[index].address_id,
                idempotency_key=f"demo-order-{index + 1:03}", status="CONFIRMED",
                subtotal=product.price_per_unit, tax_amount=Decimal("0.00"),
                discount_amount=Decimal("0.00"), total_amount=product.price_per_unit,
            )
            db.session.add(order)
            db.session.flush()
            db.session.add(OrderItem(
                order_id=order.order_id, product_id=product.product_id, product_name=product.name,
                unit=product.unit, quantity=Decimal("1.00"),
                unit_price=product.price_per_unit, line_total=product.price_per_unit,
            ))

        for customer in customers:
            record = delivered_records.get(customer.user_id)
            if not record:
                continue
            delivery, product, subscription = record
            amount = product.price_per_unit * subscription.quantity
            bill = Bill(
                user_id=customer.user_id, billing_month=delivery.scheduled_date.month,
                billing_year=delivery.scheduled_date.year,
                subtotal=amount, tax_amount=Decimal("0.00"), discount_amount=Decimal("0.00"),
                total_amount=amount, amount_paid=Decimal("0.00"), payment_status="UNPAID",
            )
            db.session.add(bill)
            db.session.flush()
            db.session.add(BillLineItem(
                bill_id=bill.bill_id, description=f"{product.name} subscription delivery",
                service_date=delivery.scheduled_date, quantity=subscription.quantity,
                unit=product.unit, unit_price=product.price_per_unit, line_total=amount,
            ))
            customer_number = int(customer.email.removeprefix("customer").split("@")[0])
            paid = amount if customer_number == 1 else (
                (amount / 2).quantize(Decimal("0.01")) if customer_number == 2 else Decimal("0.00")
            )
            if paid:
                db.session.add(PaymentTransaction(
                    bill_id=bill.bill_id, received_by_user_id=admin.user_id,
                    idempotency_key=f"demo-payment-{customer_number:03}", amount=paid,
                    method="UPI" if customer_number == 1 else "CASH",
                    reference=f"DEMO-RECEIPT-{customer_number:03}",
                ))
                bill.amount_paid = paid
                bill.payment_status = "PAID" if paid >= amount else "PARTIAL"

        for index, customer in enumerate(customers[:3], 1):
            db.session.add(Complaint(
                user_id=customer.user_id, assigned_to_user_id=admin.user_id,
                subject="Delivery service feedback",
                description=f"Fictional reviewer example complaint {index}.",
                status="OPEN" if index == 1 else "RESOLVED",
                resolution_notes=None if index == 1 else "Resolved for demonstration purposes.",
            ))
        for customer in customers:
            db.session.add(Notification(
                user_id=customer.user_id, channel="IN_APP",
                subject="Welcome to the Milkroute review demo",
                message="Fictional demo data only. Do not enter personal or payment details.",
            ))
        db.session.add(AuditLog(
            actor_user_id=admin.user_id, action="demo.seed", entity_type="review_dataset",
            entity_id="v1", details="Fictional college project review dataset.",
        ))
        db.session.commit()
        print("Fictional Milkroute reviewer data seeded into the isolated database.")
        print("Login accounts are documented in the project README.")


if __name__ == "__main__":
    try:
        seed()
    except SystemExit:
        raise
    except Exception:
        if _seed_app is not None:
            with _seed_app.app_context():
                db.session.rollback()
                _seed_app.logger.exception("Demo seed failed; transaction rolled back.")
        else:
            db.session.rollback()
            print("Demo seed failed; transaction rolled back.", file=sys.stderr)
        raise
