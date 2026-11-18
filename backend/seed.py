import os
from datetime import date, timedelta

from app import app
from extensions import db
from models import Delivery, DeliveryExec, Product, Subscription, User
from routes.auth import hash_password
from services.delivery import make_qr_hash


def seed():
    with app.app_context():
        if app.config.get('APP_ENV', 'development').lower() == 'production':
            raise RuntimeError('Demo seeding is disabled in production.')
        if os.getenv('ALLOW_DEMO_SEED', '').strip().lower() != 'true':
            raise RuntimeError('Set ALLOW_DEMO_SEED=true explicitly for a disposable demo environment.')

        # Schema creation belongs to Alembic. Refuse to seed an uninitialized database
        # instead of creating a partial schema that bypasses the reviewed migrations.
        db.session.execute(db.select(User.user_id).limit(1)).all()
        if User.query.filter_by(email='admin@example.test').first():
            print('Demo data already exists; no rows changed.')
            return

        admin = User(name='Demo Admin', email='admin@example.test',
                     password_hash=hash_password('DemoAdmin!234'), role='ADMIN',
                     phone='9000000000', address='Dairy office', area='Central')
        db.session.add(admin)
        areas = ['North', 'South']
        executives = []
        for index, area in enumerate(areas, 1):
            user = User(name=f'Demo Executive {index}', email=f'executive{index}@example.test',
                        password_hash=hash_password(f'DemoExec!{index}234'), role='DELIVERY',
                        phone=f'900000000{index}', address=f'{area} depot', area=area)
            db.session.add(user)
            db.session.flush()
            executive = DeliveryExec(user_id=user.user_id, assigned_area=area)
            db.session.add(executive)
            executives.append(executive)

        customers = []
        for index in range(1, 11):
            area = areas[(index - 1) % 2]
            customer = User(name=f'Demo Customer {index}', email=f'customer{index}@example.test',
                             password_hash=hash_password('DemoCustomer!234'), role='CUSTOMER',
                             phone=f'911000{index:04}', address=f'{index} Example Street', area=area)
            db.session.add(customer)
            customers.append(customer)

        products = []
        catalog = [
            ('Cow Milk', 56, 'litre', 'Milk'), ('Buffalo Milk', 68, 'litre', 'Milk'),
            ('Curd', 45, 'kg', 'Dairy'), ('Paneer', 360, 'kg', 'Dairy'),
            ('Ghee', 600, 'kg', 'Dairy'), ('Butter', 55, 'packet', 'Dairy'),
        ]
        for name, price, unit, category in catalog:
            product = Product(name=name, price_per_unit=price, unit=unit, category=category,
                               stock_qty=1000, reorder_level=20)
            db.session.add(product)
            products.append(product)

        db.session.flush()
        today = date.today()
        for index, customer in enumerate(customers):
            subscription = Subscription(
                user_id=customer.user_id, product_id=products[index % len(products)].product_id,
                quantity=1, plan_type='DAILY', status='ACTIVE',
                start_date=today - timedelta(days=1),
            )
            db.session.add(subscription)
            db.session.flush()
            delivery = Delivery(
                sub_id=subscription.sub_id, exec_id=executives[index % 2].exec_id,
                scheduled_date=today + timedelta(days=1), status='PENDING',
            )
            db.session.add(delivery)
            db.session.flush()
            delivery.qr_hash = make_qr_hash(delivery.delivery_id, subscription.sub_id,
                                             delivery.scheduled_date)

        db.session.commit()
        print('Seeded fictional Milkroute demo data.')


if __name__ == '__main__':
    seed()
