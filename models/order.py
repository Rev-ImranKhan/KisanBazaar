from datetime import datetime
from extensions import db

class Cart(db.Model):
    __tablename__ = 'cart'
    id = db.Column(db.Integer, primary_key=True)
    buyer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    crop_id = db.Column(db.Integer, db.ForeignKey('crops.id'), nullable=False)
    quantity = db.Column(db.Float, nullable=False, default=1)
    negotiated_price = db.Column(db.Float, nullable=True)  # if negotiated
    added_at = db.Column(db.DateTime, default=datetime.utcnow)
    crop = db.relationship('Crop', backref='cart_items')
    buyer = db.relationship('User', backref='cart_items')


class NegotiationRequest(db.Model):
    __tablename__ = 'negotiation_requests'
    id = db.Column(db.Integer, primary_key=True)
    crop_id = db.Column(db.Integer, db.ForeignKey('crops.id'), nullable=False)
    buyer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    farmer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    buyer_price = db.Column(db.Float, nullable=False)       # buyer offered
    counter_price = db.Column(db.Float, nullable=True)      # farmer counter
    final_price = db.Column(db.Float, nullable=True)        # agreed price
    status = db.Column(db.String(20), default='pending')    # pending/countered/accepted/rejected
    message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    crop = db.relationship('Crop', backref='negotiations')
    buyer = db.relationship('User', backref='negotiations_sent', foreign_keys=[buyer_id])
    farmer = db.relationship('User', backref='negotiations_received', foreign_keys=[farmer_id])


class Order(db.Model):
    __tablename__ = 'orders'
    id = db.Column(db.Integer, primary_key=True)
    buyer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    farmer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(30), default='pending')
    delivery_address = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    items = db.relationship('OrderItem', backref='order', lazy=True)
    transport = db.relationship('TransportBooking', backref='order', uselist=False)
    delivery_request_status = db.Column(db.String(20), default=None)
# None / requested / accepted / rejected


class OrderItem(db.Model):
    __tablename__ = 'order_items'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    crop_id = db.Column(db.Integer, db.ForeignKey('crops.id'), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    price_at_purchase = db.Column(db.Float, nullable=False)


class Review(db.Model):
    __tablename__ = 'reviews'
    id = db.Column(db.Integer, primary_key=True)
    buyer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    farmer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    order = db.relationship('Order', backref='review')


class TransportBooking(db.Model):
    __tablename__ = 'transport_bookings'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    buyer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    transport_type = db.Column(db.String(50))   # tempo / truck / mini_van
    pickup_city = db.Column(db.String(100))
    delivery_city = db.Column(db.String(100))
    distance_km = db.Column(db.Float)
    estimated_cost = db.Column(db.Float)
    transporter_name = db.Column(db.String(100))
    transporter_phone = db.Column(db.String(15))
    status = db.Column(db.String(20), default='booked')  # booked/in_transit/delivered
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    buyer = db.relationship('User', backref='transport_bookings')
