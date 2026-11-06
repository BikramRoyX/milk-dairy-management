from datetime import datetime
from .extensions import db


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum("admin", "delivery_executive", "customer", name="user_roles"), nullable=False)
    phone = db.Column(db.String(30))
    address = db.Column(db.String(500))
    area = db.Column(db.String(120))
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)


class Product(db.Model):
    __tablename__ = "products"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    description = db.Column(db.Text)
    unit = db.Column(db.String(30), nullable=False, default="litre")
    price = db.Column(db.Numeric(10, 2), nullable=False)
    stock_quantity = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    low_stock_threshold = db.Column(db.Numeric(10, 2), nullable=False, default=5)
    is_available = db.Column(db.Boolean, nullable=False, default=True)


class Subscription(db.Model):
    __tablename__ = "subscriptions"
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    quantity = db.Column(db.Numeric(8, 2), nullable=False)
    frequency = db.Column(db.Enum("daily", "weekly", "monthly", name="subscription_frequencies"), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)
    status = db.Column(db.Enum("active", "paused", "cancelled", name="subscription_statuses"), nullable=False, default="active")
    customer = db.relationship("User", backref="subscriptions")
    product = db.relationship("Product")


class Delivery(db.Model):
    __tablename__ = "deliveries"
    id = db.Column(db.Integer, primary_key=True)
    subscription_id = db.Column(db.Integer, db.ForeignKey("subscriptions.id"), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    executive_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    scheduled_for = db.Column(db.DateTime, nullable=False, index=True)
    status = db.Column(db.Enum("scheduled", "delivered", "missed", "cancelled", name="delivery_statuses"), nullable=False, default="scheduled")
    qr_token = db.Column(db.String(64), unique=True)
    confirmed_at = db.Column(db.DateTime)
    subscription = db.relationship("Subscription")
    customer = db.relationship("User", foreign_keys=[customer_id])
    executive = db.relationship("User", foreign_keys=[executive_id])


class Complaint(db.Model):
    __tablename__ = "complaints"
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    delivery_id = db.Column(db.Integer, db.ForeignKey("deliveries.id"))
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.Enum("open", "in_progress", "resolved", name="complaint_statuses"), nullable=False, default="open")
    rating = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    customer = db.relationship("User")
    delivery = db.relationship("Delivery")


class StockReceipt(db.Model):
    __tablename__ = "stock_receipts"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    supplier_name = db.Column(db.String(160), nullable=False)
    quantity = db.Column(db.Numeric(10, 2), nullable=False)
    received_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    product = db.relationship("Product")


class MonthlyBill(db.Model):
    __tablename__ = "monthly_bills"
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    billing_month = db.Column(db.String(7), nullable=False)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    generated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    customer = db.relationship("User")
    __table_args__ = (db.UniqueConstraint("customer_id", "billing_month", name="uq_customer_month_bill"),)
