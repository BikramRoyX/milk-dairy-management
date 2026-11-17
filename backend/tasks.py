from datetime import timedelta
from celery import Celery
from celery.schedules import crontab
from app import app
from extensions import db
from models import User,Product
from services.delivery import business_today,expire_missed_deliveries,generate_schedule
from routes.billing import generate_bill
if not app.config.get('CELERY_ENABLED'):
    raise RuntimeError('Background jobs are disabled; set CELERY_ENABLED=true and configure REDIS_URL to start a worker.')
celery=Celery('dairy',broker=app.config['CELERY_BROKER_URL'])
celery.conf.timezone='Asia/Kolkata'
celery.conf.beat_schedule={'daily-schedule':{'task':'tasks.daily_schedule','schedule':crontab(hour=20,minute=0)},'monthly-bills':{'task':'tasks.monthly_bills','schedule':crontab(day_of_month=1,hour=2,minute=0)},'low-stock-check':{'task':'tasks.low_stock_check','schedule':crontab(hour=6,minute=0)}}
@celery.task(name='tasks.daily_schedule')
def daily_schedule():
    with app.app_context():
        day = business_today()
        expire_missed_deliveries(day)
        return generate_schedule(day + timedelta(days=1))
@celery.task(name='tasks.monthly_bills')
def monthly_bills():
    with app.app_context():
        previous=business_today().replace(day=1)-timedelta(days=1);count=0
        for user in User.query.filter_by(role='CUSTOMER').all():
            if generate_bill(user,previous.month,previous.year):count+=1
        db.session.commit()
        return count
@celery.task(name='tasks.low_stock_check')
def low_stock_check():
    with app.app_context():
        low=Product.query.filter(Product.is_active.is_(True),Product.stock_qty<=Product.reorder_level).all()
        if low:notify_admins('Low stock: '+', '.join(p.name for p in low));db.session.commit()
        return len(low)
from services.inventory import notify_admins
