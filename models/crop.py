from datetime import datetime
from extensions import db

class Category(db.Model):
    __tablename__ = 'categories'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    image = db.Column(db.String(200), default='default_category.png')
    crops = db.relationship('Crop', backref='category', lazy=True)


class Crop(db.Model):
    __tablename__ = 'crops'
    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    price_per_kg = db.Column(db.Float, nullable=False)
    quantity_available = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(20), default='kg')
    city = db.Column(db.String(100))
    state = db.Column(db.String(100))
    image = db.Column(db.String(200), default='default_crop.png')
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    order_items = db.relationship('OrderItem', backref='crop', lazy=True)


class MandiRate(db.Model):
    __tablename__ = 'mandi_rates'
    id = db.Column(db.Integer, primary_key=True)
    crop_name = db.Column(db.String(150), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    rate_per_kg = db.Column(db.Float, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class MandiRateHistory(db.Model):
    __tablename__ = 'mandi_rate_history'
    id = db.Column(db.Integer, primary_key=True)
    crop_name = db.Column(db.String(150), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    rate_per_kg = db.Column(db.Float, nullable=False)
    date = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
