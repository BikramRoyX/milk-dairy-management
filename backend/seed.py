import os
import sys
from datetime import date
from decimal import Decimal
from faker import Faker

sys.path.insert(0, os.path.dirname(__file__))
from app import create_app
from extensions import bcrypt, db
from models import Delivery, Product, Subscription, User

fake = Faker()


def seed():
    app = create_app()
    with app.app_context():
        db.create_all()
        if User.query.first():
            print("Seed data already exists; no changes made.")
            return
        admin = User(full_name="Demo Admin", email="admin@example.test", password_hash=bcrypt.generate_password_hash("DemoAdmin!234").decode(), role="admin")
        executives = [User(full_name=f"Demo Executive {i}", email=f"executive{i}@example.test", password_hash=bcrypt.generate_password_hash(f"DemoExec!{i}234").decode(), role="delivery_executive", area=f"Area {i}") for i in range(1, 3)]
        customers = [User(full_name=fake.name(), email=f"customer{i}@example.test", password_hash=bcrypt.generate_password_hash("DemoCustomer!234").decode(), role="customer", phone=fake.phone_number()[:30], address=fake.address()[:500], area=f"Area {(i % 2) + 1}") for i in range(1, 11)]
        products = [Product(name=n, description=f"Demo {n}", price=Decimal(p), stock_quantity=Decimal("50"), low_stock_threshold=Decimal("8")) for n, p in [("Whole Milk", "2.50"), ("Toned Milk", "2.00"), ("Curd", "1.80"), ("Paneer", "6.00"), ("Butter", "4.50"), ("Ghee", "8.00")]]
        db.session.add_all([admin, *executives, *customers, *products])
        db.session.flush()
        subscriptions = [Subscription(customer_id=customer.id, product_id=products[i % len(products)].id, quantity=Decimal("1"), frequency=("daily", "weekly", "monthly")[i % 3], start_date=date.today()) for i, customer in enumerate(customers)]
        db.session.add_all(subscriptions)
        db.session.flush()
        from datetime import datetime, timedelta
        for i, sub in enumerate(subscriptions):
            db.session.add(Delivery(subscription_id=sub.id, customer_id=sub.customer_id, executive_id=executives[i % 2].id, scheduled_for=datetime.utcnow() + timedelta(days=i), status="scheduled"))
        db.session.commit()
        print("Seeded fake demo users, products, subscriptions and deliveries.")

if __name__ == "__main__":
    seed()
