from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from extensions import db

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    phone = db.Column(db.String(15))
    city = db.Column(db.String(100))
    state = db.Column(db.String(100))
    address = db.Column(db.Text)
    profile_pic = db.Column(db.String(200), default='default.png')
    is_verified = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    crops = db.relationship('Crop', backref='farmer', lazy=True, foreign_keys='Crop.farmer_id')
    buyer_orders = db.relationship('Order', backref='buyer', lazy=True, foreign_keys='Order.buyer_id')
    farmer_orders = db.relationship('Order', backref='farmer', lazy=True, foreign_keys='Order.farmer_id')
    reviews_given = db.relationship('Review', backref='buyer', lazy=True, foreign_keys='Review.buyer_id')
    reviews_received = db.relationship('Review', backref='farmer', lazy=True, foreign_keys='Review.farmer_id')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def avg_rating(self):
        if not self.reviews_received:
            return 0
        return round(sum(r.rating for r in self.reviews_received) / len(self.reviews_received), 1)


class OTPToken(db.Model):
    __tablename__ = 'otp_tokens'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    otp_code = db.Column(db.String(6), nullable=False)
    purpose = db.Column(db.String(30), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    is_used = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', backref='otp_tokens')
