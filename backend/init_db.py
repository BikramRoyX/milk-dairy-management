"""Create missing tables from the SQLAlchemy models. Idempotent; seeds nothing."""
from app import app
from extensions import db

with app.app_context():
    db.create_all()
    print('Database tables ready')
