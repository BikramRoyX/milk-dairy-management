from datetime import date,timedelta
from extensions import db
from app import app
from models import User,Product,DeliveryExec,Subscription,Delivery
from routes.auth import hash_password
from services.delivery import make_qr_hash

def seed():
    with app.app_context():
        db.create_all()
        if User.query.filter_by(email='admin@example.test').first():print('Demo data already exists');return
        admin=User(name='Demo Admin',email='admin@example.test',password_hash=hash_password('DemoAdmin!234'),role='ADMIN',phone='9000000000',address='Dairy office',area='Central');db.session.add(admin)
        areas=['North','South']
        executives=[]
        for i,area in enumerate(areas,1):
            user=User(name=f'Demo Executive {i}',email=f'executive{i}@example.test',password_hash=hash_password(f'DemoExec!{i}234'),role='DELIVERY',phone=f'900000000{i}',address=f'{area} depot',area=area);db.session.add(user);db.session.flush();ex=DeliveryExec(user_id=user.user_id,assigned_area=area);db.session.add(ex);executives.append(ex)
        customers=[]
        for i in range(1,11):
            area=areas[(i-1)%2];u=User(name=f'Demo Customer {i}',email=f'customer{i}@example.test',password_hash=hash_password('DemoCustomer!234'),role='CUSTOMER',phone=f'911000{i:04}',address=f'{i} Example Street',area=area);db.session.add(u);customers.append(u)
        products=[]
        for name,price,unit,category in [('Cow Milk',56,'litre','Milk'),('Buffalo Milk',68,'litre','Milk'),('Curd',45,'kg','Dairy'),('Paneer',360,'kg','Dairy'),('Ghee',600,'kg','Dairy'),('Butter',55,'packet','Dairy')]:
            p=Product(name=name,price_per_unit=price,unit=unit,category=category,stock_qty=1000,reorder_level=20);db.session.add(p);products.append(p)
        db.session.flush();today=date.today()
        for i,user in enumerate(customers):
            sub=Subscription(user_id=user.user_id,product_id=products[i%len(products)].product_id,quantity=1,plan_type='DAILY',status='ACTIVE',start_date=today-timedelta(days=1));db.session.add(sub);db.session.flush()
            delivery=Delivery(sub_id=sub.sub_id,exec_id=executives[i%2].exec_id,scheduled_date=today+timedelta(days=1),status='PENDING');db.session.add(delivery);db.session.flush();delivery.qr_hash=make_qr_hash(delivery.delivery_id,sub.sub_id,delivery.scheduled_date)
        db.session.commit();print('Seeded fake dairy demo data.')
if __name__=='__main__':seed()
