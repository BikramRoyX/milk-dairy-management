from datetime import datetime
from extensions import db


class User(db.Model):
    __tablename__ = 'users'
    user_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum('ADMIN', 'CUSTOMER', 'DELIVERY'), nullable=False)
    phone = db.Column(db.String(15), nullable=False)
    address = db.Column(db.Text, nullable=False)
    area = db.Column(db.String(60), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)


class Product(db.Model):
    __tablename__ = 'products'
    product_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price_per_unit = db.Column(db.Numeric(10, 2), nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    stock_qty = db.Column(db.Numeric(8, 2), nullable=False, default=0)
    reorder_level = db.Column(db.Numeric(8, 2), nullable=False, default=0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)


class Subscription(db.Model):
    __tablename__ = 'subscriptions'
    sub_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='RESTRICT'), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.product_id', ondelete='RESTRICT'), nullable=False)
    quantity = db.Column(db.Numeric(8, 2), nullable=False)
    plan_type = db.Column(db.Enum('DAILY', 'WEEKLY', 'MONTHLY'), nullable=False)
    status = db.Column(db.Enum('ACTIVE', 'PAUSED', 'CANCELLED'), nullable=False, default='ACTIVE')
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)
    user = db.relationship('User')
    product = db.relationship('Product')


class DeliveryExec(db.Model):
    __tablename__ = 'delivery_execs'
    exec_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), unique=True, nullable=False)
    assigned_area = db.Column(db.String(60), nullable=False)
    vehicle_number = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    user = db.relationship('User')


class Delivery(db.Model):
    __tablename__ = 'deliveries'
    __table_args__ = (db.UniqueConstraint('sub_id', 'scheduled_date', name='uq_sub_date'),
                      db.Index('ix_deliveries_date_status', 'scheduled_date', 'status'))
    delivery_id = db.Column(db.Integer, primary_key=True)
    sub_id = db.Column(db.Integer, db.ForeignKey('subscriptions.sub_id'), nullable=False)
    exec_id = db.Column(db.Integer, db.ForeignKey('delivery_execs.exec_id'))
    scheduled_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.Enum('PENDING', 'DELIVERED', 'FAILED'), nullable=False, default='PENDING')
    qr_hash = db.Column(db.String(64))
    confirmed_at = db.Column(db.DateTime)
    subscription = db.relationship('Subscription')


class Bill(db.Model):
    __tablename__ = 'bills'
    __table_args__ = (db.UniqueConstraint('user_id', 'billing_month', 'billing_year', name='uq_bill'),)
    bill_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False, index=True)
    billing_month = db.Column(db.Integer, nullable=False)
    billing_year = db.Column(db.Integer, nullable=False)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    amount_paid = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    payment_status = db.Column(db.Enum('UNPAID', 'PARTIAL', 'PAID'), nullable=False, default='UNPAID')
    generated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    user = db.relationship('User')
    items = db.relationship('InvoiceItem', back_populates='bill', cascade='all, delete-orphan', order_by='InvoiceItem.item_id')
    payments = db.relationship('Payment', back_populates='bill', order_by='Payment.created_at')


class InvoiceItem(db.Model):
    __tablename__ = 'invoice_items'
    __table_args__ = (db.UniqueConstraint('delivery_id', name='uq_invoice_item_delivery'),)
    item_id = db.Column(db.Integer, primary_key=True)
    bill_id = db.Column(db.Integer, db.ForeignKey('bills.bill_id', ondelete='CASCADE'), nullable=False, index=True)
    delivery_id = db.Column(db.Integer, db.ForeignKey('deliveries.delivery_id'), nullable=False)
    delivery_date = db.Column(db.Date, nullable=False)
    product_name = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Numeric(8, 2), nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    line_total = db.Column(db.Numeric(10, 2), nullable=False)
    bill = db.relationship('Bill', back_populates='items')


class Payment(db.Model):
    __tablename__ = 'payments'
    payment_id = db.Column(db.Integer, primary_key=True)
    bill_id = db.Column(db.Integer, db.ForeignKey('bills.bill_id'), nullable=False, index=True)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    method = db.Column(db.String(40), nullable=False, default='CASH')
    reference = db.Column(db.String(100))
    recorded_by = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    bill = db.relationship('Bill', back_populates='payments')
    recorder = db.relationship('User')


class Complaint(db.Model):
    __tablename__ = 'complaints'
    complaint_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    subject = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.Enum('OPEN', 'IN_PROGRESS', 'RESOLVED'), nullable=False, default='OPEN')
    rating = db.Column(db.SmallInteger)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    resolved_at = db.Column(db.DateTime)


class Notification(db.Model):
    __tablename__ = 'notifications'
    notif_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    channel = db.Column(db.Enum('EMAIL', 'SMS', 'IN_APP'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    sent_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)


class Supplier(db.Model):
    __tablename__ = 'suppliers'
    supplier_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(15), nullable=False)
    address = db.Column(db.Text)
    is_active = db.Column(db.Boolean, nullable=False, default=True)


class StockReceipt(db.Model):
    __tablename__ = 'stock_receipts'
    receipt_id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.supplier_id'), nullable=False)
    quantity = db.Column(db.Numeric(8, 2), nullable=False)
    unit_cost = db.Column(db.Numeric(10, 2), nullable=False)
    received_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)


class StockMovement(db.Model):
    __tablename__ = 'stock_movements'
    movement_id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False, index=True)
    quantity_change = db.Column(db.Numeric(8, 2), nullable=False)
    quantity_after = db.Column(db.Numeric(8, 2), nullable=False)
    reason = db.Column(db.String(40), nullable=False)
    reference_id = db.Column(db.Integer)
    created_by = db.Column(db.Integer, db.ForeignKey('users.user_id'))
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    product = db.relationship('Product')
    actor = db.relationship('User')


class LoginAttempt(db.Model):
    __tablename__ = 'login_attempts'
    attempt_id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), nullable=False, index=True)
    remote_addr = db.Column(db.String(64), nullable=False, index=True)
    attempted_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)


class PasswordReset(db.Model):
    __tablename__ = 'password_resets'
    reset_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False, index=True)
    token_hash = db.Column(db.String(64), nullable=False, unique=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    used_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    user = db.relationship('User')
