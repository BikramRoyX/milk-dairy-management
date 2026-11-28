from datetime import datetime, timezone
from sqlalchemy import Identity
from sqlalchemy.types import DateTime, TypeDecorator

from extensions import db


class UTCDateTime(TypeDecorator):
    """Store UTC instants consistently while keeping SQLite/MySQL test compatibility."""
    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        value = value.astimezone(timezone.utc)
        # Those dialects store a naive timestamp; the application contract is UTC.
        if dialect.name in ('sqlite', 'mysql', 'mariadb'):
            return value.replace(tzinfo=None)
        return value

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


def utc_now():
    return datetime.now(timezone.utc)


def enum_values(constraint_name, *values):
    """Use portable VARCHAR + CHECK semantics across supported SQL databases."""
    return db.Enum(*values, name=constraint_name, native_enum=False, create_constraint=True)


def generated_id_column():
    return db.Column(db.Integer, Identity(always=False), primary_key=True)


class User(db.Model):
    __tablename__ = 'users'
    __table_args__ = (db.Index('ix_users_role_active', 'role', 'is_active'),)
    user_id = generated_id_column()
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(enum_values('ck_users_role_enum', 'ADMIN', 'CUSTOMER', 'DELIVERY'), nullable=False)
    phone = db.Column(db.String(15), nullable=False)
    address = db.Column(db.Text, nullable=False)
    area = db.Column(db.String(60), nullable=False)
    business_name = db.Column(db.String(120))
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    auth_version = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(UTCDateTime(), nullable=False, default=utc_now)


class CustomerAddress(db.Model):
    __tablename__ = 'customer_addresses'
    __table_args__ = (db.Index('ix_customer_addresses_user', 'user_id', 'is_default'),)
    address_id = generated_id_column()
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    label = db.Column(db.String(40), nullable=False, default='Home')
    address = db.Column(db.Text, nullable=False)
    area = db.Column(db.String(60), nullable=False)
    phone = db.Column(db.String(15), nullable=False)
    is_default = db.Column(db.Boolean, nullable=False, default=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(UTCDateTime(), nullable=False, default=utc_now)
    user = db.relationship('User')


class Product(db.Model):
    __tablename__ = 'products'
    __table_args__ = (db.CheckConstraint('price_per_unit > 0', name='ck_products_price_positive'),
                      db.CheckConstraint('stock_qty >= 0', name='ck_products_stock_nonnegative'),
                      db.Index('ix_products_category_active', 'category', 'is_active'))
    product_id = generated_id_column()
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(500))
    image_url = db.Column(db.String(500))
    price_per_unit = db.Column(db.Numeric(10, 2), nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    stock_qty = db.Column(db.Numeric(8, 2), nullable=False, default=0)
    reorder_level = db.Column(db.Numeric(8, 2), nullable=False, default=0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)


class Subscription(db.Model):
    __tablename__ = 'subscriptions'
    __table_args__ = (db.CheckConstraint('quantity > 0', name='ck_subscriptions_quantity_positive'),
                      db.Index('ix_subscriptions_status_start', 'status', 'start_date'))
    sub_id = generated_id_column()
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='RESTRICT'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.product_id', ondelete='RESTRICT'), nullable=False)
    quantity = db.Column(db.Numeric(8, 2), nullable=False)
    unit_price = db.Column(db.Numeric(10, 2))
    plan_type = db.Column(enum_values('ck_subscriptions_plan_type_enum', 'DAILY', 'WEEKLY', 'MONTHLY'), nullable=False)
    status = db.Column(enum_values('ck_subscriptions_status_enum', 'ACTIVE', 'PAUSED', 'CANCELLED'), nullable=False, default='ACTIVE')
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)
    user = db.relationship('User')
    product = db.relationship('Product')


class SubscriptionSkip(db.Model):
    __tablename__ = 'subscription_skips'
    __table_args__ = (db.UniqueConstraint('sub_id', 'skip_date', name='uq_subscription_skip_date'),)
    skip_id = generated_id_column()
    sub_id = db.Column(db.Integer, db.ForeignKey('subscriptions.sub_id', ondelete='CASCADE'), nullable=False)
    skip_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.String(240))
    created_at = db.Column(UTCDateTime(), nullable=False, default=utc_now)


class DeliveryExec(db.Model):
    __tablename__ = 'delivery_execs'
    exec_id = generated_id_column()
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), unique=True, nullable=False)
    assigned_area = db.Column(db.String(60), nullable=False)
    vehicle_number = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    user = db.relationship('User')


class Delivery(db.Model):
    __tablename__ = 'deliveries'
    __table_args__ = (db.UniqueConstraint('sub_id', 'scheduled_date', name='uq_sub_date'),
                      db.UniqueConstraint('order_item_id', name='uq_delivery_order_item'),
                      db.CheckConstraint(
                          '(sub_id IS NOT NULL AND order_item_id IS NULL) OR '
                          '(sub_id IS NULL AND order_item_id IS NOT NULL)',
                          name='ck_delivery_exactly_one_source'),
                      db.Index('ix_deliveries_exec_date_status', 'exec_id', 'scheduled_date', 'status'))
    delivery_id = generated_id_column()
    sub_id = db.Column(db.Integer, db.ForeignKey('subscriptions.sub_id'))
    order_item_id = db.Column(db.Integer, db.ForeignKey('order_items.item_id'))
    exec_id = db.Column(db.Integer, db.ForeignKey('delivery_execs.exec_id'))
    scheduled_date = db.Column(db.Date, nullable=False)
    status = db.Column(enum_values('ck_deliveries_status_enum', 'PENDING', 'DELIVERED', 'FAILED', 'SKIPPED', 'EXPIRED'), nullable=False, default='PENDING')
    qr_hash = db.Column(db.String(64))
    qr_nonce = db.Column(db.String(48))
    qr_expires_at = db.Column(UTCDateTime())
    exception_reason = db.Column(db.String(240))
    confirmed_at = db.Column(UTCDateTime())
    subscription = db.relationship('Subscription')
    order_item = db.relationship('OrderItem', back_populates='delivery')
    executive = db.relationship('DeliveryExec')


class Order(db.Model):
    __tablename__ = 'orders'
    __table_args__ = (db.UniqueConstraint('user_id', 'idempotency_key', name='uq_order_idempotency'),
                      db.Index('ix_orders_user_created', 'user_id', 'created_at'),
                      db.Index('ix_orders_status_created', 'status', 'created_at'))
    order_id = generated_id_column()
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    address_id = db.Column(db.Integer, db.ForeignKey('customer_addresses.address_id'))
    idempotency_key = db.Column(db.String(80), nullable=False)
    status = db.Column(enum_values('ck_orders_status_enum', 'CONFIRMED', 'FULFILLED', 'CANCELLED'), nullable=False, default='CONFIRMED')
    subtotal = db.Column(db.Numeric(10, 2), nullable=False)
    tax_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    discount_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    created_at = db.Column(UTCDateTime(), nullable=False, default=utc_now)
    user = db.relationship('User')
    address = db.relationship('CustomerAddress')
    items = db.relationship('OrderItem', cascade='all, delete-orphan', order_by='OrderItem.item_id',
                             back_populates='order')


class OrderItem(db.Model):
    __tablename__ = 'order_items'
    __table_args__ = (db.CheckConstraint('quantity > 0', name='ck_order_items_quantity_positive'),)
    item_id = generated_id_column()
    order_id = db.Column(db.Integer, db.ForeignKey('orders.order_id', ondelete='CASCADE'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
    product_name = db.Column(db.String(100), nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    quantity = db.Column(db.Numeric(8, 2), nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    line_total = db.Column(db.Numeric(10, 2), nullable=False)
    order = db.relationship('Order', back_populates='items')
    product = db.relationship('Product')
    delivery = db.relationship('Delivery', back_populates='order_item', uselist=False)


class Bill(db.Model):
    __tablename__ = 'bills'
    __table_args__ = (db.UniqueConstraint('user_id', 'billing_month', 'billing_year', name='uq_bill'),
                      db.Index('ix_bills_status_generated', 'payment_status', 'generated_at'))
    bill_id = generated_id_column()
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    billing_month = db.Column(db.Integer, nullable=False)
    billing_year = db.Column(db.Integer, nullable=False)
    subtotal = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    tax_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    discount_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    amount_paid = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    payment_status = db.Column(enum_values('ck_bills_payment_status_enum', 'UNPAID', 'PARTIAL', 'PAID'), nullable=False, default='UNPAID')
    generated_at = db.Column(UTCDateTime(), nullable=False, default=utc_now)
    user = db.relationship('User')
    items = db.relationship('BillLineItem', cascade='all, delete-orphan', order_by='BillLineItem.line_id')
    payments = db.relationship('PaymentTransaction', cascade='all, delete-orphan', order_by='PaymentTransaction.payment_id')


class BillLineItem(db.Model):
    __tablename__ = 'bill_line_items'
    line_id = generated_id_column()
    bill_id = db.Column(db.Integer, db.ForeignKey('bills.bill_id', ondelete='CASCADE'), nullable=False)
    description = db.Column(db.String(160), nullable=False)
    service_date = db.Column(db.Date)
    quantity = db.Column(db.Numeric(8, 2), nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    line_total = db.Column(db.Numeric(10, 2), nullable=False)


class PaymentTransaction(db.Model):
    __tablename__ = 'payment_transactions'
    __table_args__ = (db.CheckConstraint('amount > 0', name='ck_payment_transactions_amount_positive'),
                      db.UniqueConstraint('bill_id', 'idempotency_key', name='uq_payment_idempotency'),
                      db.Index('ix_payment_bill_created', 'bill_id', 'created_at'))
    payment_id = generated_id_column()
    bill_id = db.Column(db.Integer, db.ForeignKey('bills.bill_id'), nullable=False)
    received_by_user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    idempotency_key = db.Column(db.String(80), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    method = db.Column(enum_values('ck_payment_transactions_method_enum', 'CASH', 'UPI', 'BANK_TRANSFER', 'CARD', 'OTHER'), nullable=False, default='CASH')
    reference = db.Column(db.String(120))
    created_at = db.Column(UTCDateTime(), nullable=False, default=utc_now)


class Complaint(db.Model):
    __tablename__ = 'complaints'
    __table_args__ = (db.CheckConstraint('rating IS NULL OR rating BETWEEN 1 AND 5',
                                         name='ck_complaints_rating_range'),
                      db.Index('ix_complaints_status_created', 'status', 'created_at'))
    complaint_id = generated_id_column()
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    assigned_to_user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'))
    subject = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(enum_values('ck_complaints_status_enum', 'OPEN', 'IN_PROGRESS', 'RESOLVED'), nullable=False, default='OPEN')
    resolution_notes = db.Column(db.Text)
    rating = db.Column(db.SmallInteger)
    created_at = db.Column(UTCDateTime(), nullable=False, default=utc_now)
    resolved_at = db.Column(UTCDateTime())
    assigned_to = db.relationship('User', foreign_keys=[assigned_to_user_id])


class Notification(db.Model):
    __tablename__ = 'notifications'
    __table_args__ = (db.Index('ix_notifications_user_read', 'user_id', 'is_read', 'sent_at'),)
    notif_id = generated_id_column()
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    channel = db.Column(enum_values('ck_notifications_channel_enum', 'EMAIL', 'SMS', 'IN_APP'), nullable=False)
    subject = db.Column(db.String(160))
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, nullable=False, default=False)
    sent_at = db.Column(UTCDateTime(), nullable=False, default=utc_now)


class Supplier(db.Model):
    __tablename__ = 'suppliers'
    supplier_id = generated_id_column()
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(15), nullable=False)
    address = db.Column(db.Text)
    is_active = db.Column(db.Boolean, nullable=False, default=True)


class SupplierPurchase(db.Model):
    __tablename__ = 'supplier_purchases'
    __table_args__ = (db.UniqueConstraint('supplier_id', 'idempotency_key', name='uq_supplier_purchase_idempotency'),)
    purchase_id = generated_id_column()
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.supplier_id'), nullable=False)
    created_by_user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    idempotency_key = db.Column(db.String(80), nullable=False)
    status = db.Column(enum_values('ck_supplier_purchases_status_enum', 'RECEIVED', 'CANCELLED'), nullable=False, default='RECEIVED')
    total_cost = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    received_at = db.Column(UTCDateTime(), nullable=False, default=utc_now)
    supplier = db.relationship('Supplier')
    items = db.relationship('SupplierPurchaseItem', cascade='all, delete-orphan', order_by='SupplierPurchaseItem.item_id')


class SupplierPurchaseItem(db.Model):
    __tablename__ = 'supplier_purchase_items'
    __table_args__ = (db.CheckConstraint('quantity > 0', name='ck_supplier_purchase_items_quantity_positive'),
                      db.CheckConstraint('unit_cost >= 0', name='ck_supplier_purchase_items_unit_cost_nonnegative'))
    item_id = generated_id_column()
    purchase_id = db.Column(db.Integer, db.ForeignKey('supplier_purchases.purchase_id', ondelete='CASCADE'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
    quantity = db.Column(db.Numeric(8, 2), nullable=False)
    unit_cost = db.Column(db.Numeric(10, 2), nullable=False)
    product = db.relationship('Product')


class StockReceipt(db.Model):
    __tablename__ = 'stock_receipts'
    __table_args__ = (db.CheckConstraint('quantity > 0', name='ck_stock_receipts_quantity_positive'),
                      db.CheckConstraint('unit_cost >= 0', name='ck_stock_receipts_unit_cost_nonnegative'))
    receipt_id = generated_id_column()
    product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.supplier_id'), nullable=False)
    purchase_id = db.Column(db.Integer, db.ForeignKey('supplier_purchases.purchase_id'))
    quantity = db.Column(db.Numeric(8, 2), nullable=False)
    unit_cost = db.Column(db.Numeric(10, 2), nullable=False)
    received_at = db.Column(UTCDateTime(), nullable=False, default=utc_now)


class StockMovement(db.Model):
    __tablename__ = 'stock_movements'
    __table_args__ = (db.Index('ix_stock_movements_product_created', 'product_id', 'created_at'),
                      db.UniqueConstraint('product_id', 'idempotency_key', name='uq_stock_movement_idempotency'))
    movement_id = generated_id_column()
    product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
    actor_user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'))
    movement_type = db.Column(enum_values('ck_stock_movements_movement_type_enum', 'RECEIPT', 'RESTOCK', 'ORDER', 'DELIVERY', 'ADJUSTMENT', 'REVERSAL'), nullable=False)
    quantity_delta = db.Column(db.Numeric(8, 2), nullable=False)
    stock_after = db.Column(db.Numeric(8, 2), nullable=False)
    reference_type = db.Column(db.String(32))
    reference_id = db.Column(db.Integer)
    note = db.Column(db.String(240))
    idempotency_key = db.Column(db.String(80))
    created_at = db.Column(UTCDateTime(), nullable=False, default=utc_now)


class RevokedToken(db.Model):
    __tablename__ = 'revoked_tokens'
    jti = db.Column(db.String(36), primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    expires_at = db.Column(UTCDateTime(), nullable=False, index=True)
    revoked_at = db.Column(UTCDateTime(), nullable=False, default=utc_now)


class PasswordResetToken(db.Model):
    __tablename__ = 'password_reset_tokens'
    token_id = generated_id_column()
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False, index=True)
    token_hash = db.Column(db.String(64), unique=True, nullable=False)
    expires_at = db.Column(UTCDateTime(), nullable=False, index=True)
    used_at = db.Column(UTCDateTime())
    created_at = db.Column(UTCDateTime(), nullable=False, default=utc_now)


class LoginAttempt(db.Model):
    __tablename__ = 'login_attempts'
    subject_hash = db.Column(db.String(64), primary_key=True)
    window_started_at = db.Column(UTCDateTime(), nullable=False)
    attempt_count = db.Column(db.Integer, nullable=False, default=0)


class AuditLog(db.Model):
    __tablename__ = 'audit_logs'
    __table_args__ = (db.Index('ix_audit_logs_actor_created', 'actor_user_id', 'created_at'),)
    audit_id = generated_id_column()
    actor_user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'))
    action = db.Column(db.String(80), nullable=False)
    entity_type = db.Column(db.String(60), nullable=False)
    entity_id = db.Column(db.String(80))
    details = db.Column(db.Text)
    created_at = db.Column(UTCDateTime(), nullable=False, default=utc_now)
