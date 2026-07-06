from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from extensions import db
from models.crop import Crop, Category, MandiRate
from models.order import Order, NegotiationRequest
from utils.helpers import save_image, INDIAN_STATES
from utils.email import send_order_email, send_negotiation_email
from utils.ai_helpers import get_price_suggestion
from functools import wraps
from models.user import User
import requests, os, uuid
from werkzeug.utils import secure_filename

farmer = Blueprint('farmer', __name__, url_prefix='/farmer')

def farmer_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if current_user.role != 'farmer':
            flash('Access denied.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated


def get_weather(city):
    try:
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1&language=en&format=json"
        geo_resp = requests.get(geo_url, timeout=5)
        geo_data = geo_resp.json()
        if not geo_data.get('results'):
            return None
        lat = geo_data['results'][0]['latitude']
        lon = geo_data['results'][0]['longitude']

        weather_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,weathercode,windspeed_10m,relative_humidity_2m&timezone=Asia/Kolkata"
        weather_resp = requests.get(weather_url, timeout=5)
        weather_data = weather_resp.json()
        current = weather_data.get('current', {})

        code = current.get('weathercode', 0)
        if code == 0: condition, emoji = 'Clear Sky', '☀️'
        elif code in [1,2,3]: condition, emoji = 'Partly Cloudy', '⛅'
        elif code in [45,48]: condition, emoji = 'Foggy', '🌫️'
        elif code in [51,53,55,61,63,65]: condition, emoji = 'Rainy', '🌧️'
        elif code in [71,73,75]: condition, emoji = 'Snowy', '❄️'
        elif code in [80,81,82]: condition, emoji = 'Rain Showers', '🌦️'
        elif code in [95,96,99]: condition, emoji = 'Thunderstorm', '⛈️'
        else: condition, emoji = 'Cloudy', '☁️'

        return {
            'temp': round(current.get('temperature_2m', 0)),
            'condition': condition,
            'emoji': emoji,
            'humidity': current.get('relative_humidity_2m', 0),
            'wind': round(current.get('windspeed_10m', 0)),
            'city': city
        }
    except:
        return None


def save_profile_pic(file):
    if file and file.filename:
        filename = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
        upload_path = os.path.join('static', 'uploads', 'profiles')
        os.makedirs(upload_path, exist_ok=True)
        file.save(os.path.join(upload_path, filename))
        return filename
    return None


@farmer.route('/dashboard')
@login_required
@farmer_required
def dashboard():
    crops = Crop.query.filter_by(farmer_id=current_user.id).all()
    orders = Order.query.filter_by(farmer_id=current_user.id).order_by(Order.created_at.desc()).limit(5).all()
    total_earnings = sum(o.total_amount for o in Order.query.filter_by(farmer_id=current_user.id, status='delivered').all())
    pending_orders = Order.query.filter_by(farmer_id=current_user.id, status='pending').count()
    pending_negotiations = NegotiationRequest.query.filter_by(farmer_id=current_user.id, status='pending').count()

    weather = None
    if current_user.city:
        weather = get_weather(current_user.city)

    return render_template('farmer/dashboard.html', crops=crops, orders=orders,
                           total_earnings=total_earnings, pending_orders=pending_orders,
                           pending_negotiations=pending_negotiations, weather=weather)


@farmer.route('/crops')
@login_required
@farmer_required
def my_crops():
    crops = Crop.query.filter_by(farmer_id=current_user.id).order_by(Crop.created_at.desc()).all()
    return render_template('farmer/crops.html', crops=crops)


@farmer.route('/crops/add', methods=['GET', 'POST'])
@login_required
@farmer_required
def add_crop():
    categories = Category.query.all()
    ai_suggestion = None

    if request.method == 'POST':
        name = request.form.get('name','').strip()
        description = request.form.get('description','').strip()
        price_per_kg = request.form.get('price_per_kg')
        quantity_available = request.form.get('quantity_available')
        unit = request.form.get('unit','kg')
        category_id = request.form.get('category_id')
        city = request.form.get('city','').strip()
        state = request.form.get('state','').strip()

        if not all([name, price_per_kg, quantity_available, category_id]):
            flash('Please fill all required fields.', 'danger')
            return render_template('farmer/add_crop.html', categories=categories, states=INDIAN_STATES)

        image_filename = None
        if 'image' in request.files:
            image_filename = save_image(request.files['image'])

        crop = Crop(
            farmer_id=current_user.id, category_id=int(category_id),
            name=name, description=description,
            price_per_kg=float(price_per_kg), quantity_available=float(quantity_available),
            unit=unit, city=city or current_user.city, state=state or current_user.state,
            image=image_filename or 'default_crop.png'
        )
        db.session.add(crop)
        db.session.commit()
        flash('Crop listed! 🌾', 'success')
        return redirect(url_for('farmer.my_crops'))

    crop_name = request.args.get('name','')
    if crop_name:
        mandi_rates = MandiRate.query.filter(MandiRate.crop_name.ilike(f'%{crop_name}%')).all()
        category_name = ''
        cat_id = request.args.get('category_id','')
        if cat_id:
            cat = Category.query.get(cat_id)
            if cat: category_name = cat.name
        ai_suggestion = get_price_suggestion(crop_name, category_name, current_user.city or 'India', mandi_rates)

    return render_template('farmer/add_crop.html', categories=categories, states=INDIAN_STATES, ai_suggestion=ai_suggestion)


@farmer.route('/crops/edit/<int:crop_id>', methods=['GET', 'POST'])
@login_required
@farmer_required
def edit_crop(crop_id):
    crop = Crop.query.filter_by(id=crop_id, farmer_id=current_user.id).first_or_404()
    categories = Category.query.all()
    if request.method == 'POST':
        crop.name = request.form.get('name', crop.name).strip()
        crop.description = request.form.get('description', crop.description).strip()
        crop.price_per_kg = float(request.form.get('price_per_kg', crop.price_per_kg))
        crop.quantity_available = float(request.form.get('quantity_available', crop.quantity_available))
        crop.unit = request.form.get('unit', crop.unit)
        crop.category_id = int(request.form.get('category_id', crop.category_id))
        crop.city = request.form.get('city', crop.city).strip()
        crop.state = request.form.get('state', crop.state).strip()
        crop.is_active = 'is_active' in request.form
        if 'image' in request.files and request.files['image'].filename:
            img = save_image(request.files['image'])
            if img: crop.image = img
        db.session.commit()
        flash('Crop updated!', 'success')
        return redirect(url_for('farmer.my_crops'))
    return render_template('farmer/edit_crop.html', crop=crop, categories=categories, states=INDIAN_STATES)


@farmer.route('/crops/delete/<int:crop_id>', methods=['POST'])
@login_required
@farmer_required
def delete_crop(crop_id):
    crop = Crop.query.filter_by(id=crop_id, farmer_id=current_user.id).first_or_404()
    db.session.delete(crop)
    db.session.commit()
    flash('Crop removed.', 'info')
    return redirect(url_for('farmer.my_crops'))


@farmer.route('/orders')
@login_required
@farmer_required
def orders():
    status_filter = request.args.get('status','all')
    query = Order.query.filter_by(farmer_id=current_user.id)
    if status_filter != 'all':
        query = query.filter_by(status=status_filter)
    orders = query.order_by(Order.created_at.desc()).all()
    return render_template('farmer/orders.html', orders=orders, status_filter=status_filter)


@farmer.route('/orders/update/<int:order_id>', methods=['POST'])
@login_required
@farmer_required
def update_order(order_id):
    order = Order.query.filter_by(id=order_id, farmer_id=current_user.id).first_or_404()
    new_status = request.form.get('status')
    if new_status in ['confirmed','dispatched','delivered','cancelled']:
        order.status = new_status
        db.session.commit()
        try:
            if new_status in ['confirmed','dispatched']:
                send_order_email(order, new_status)
        except: pass
        flash(f'Order #{order.id} marked as {new_status}.', 'success')
    return redirect(url_for('farmer.orders'))


@farmer.route('/negotiations')
@login_required
@farmer_required
def negotiations():
    negs = NegotiationRequest.query.filter_by(farmer_id=current_user.id).order_by(NegotiationRequest.created_at.desc()).all()
    return render_template('farmer/negotiations.html', negotiations=negs)


@farmer.route('/negotiations/<int:neg_id>/respond', methods=['POST'])
@login_required
@farmer_required
def respond_negotiation(neg_id):
    neg = NegotiationRequest.query.filter_by(id=neg_id, farmer_id=current_user.id).first_or_404()
    action = request.form.get('action')

    if action == 'accept':
        neg.status = 'accepted'
        neg.final_price = neg.buyer_price
        db.session.commit()
        try: send_negotiation_email(neg, 'accepted')
        except: pass
        flash('Negotiation accepted!', 'success')

    elif action == 'counter':
        counter_price = request.form.get('counter_price')
        if counter_price:
            neg.status = 'countered'
            neg.counter_price = float(counter_price)
            db.session.commit()
            try: send_negotiation_email(neg, 'countered')
            except: pass
            flash('Counter offer sent!', 'info')

    elif action == 'reject':
        neg.status = 'rejected'
        db.session.commit()
        flash('Negotiation rejected.', 'info')

    return redirect(url_for('farmer.negotiations'))


@farmer.route('/ai-price-suggest')
@login_required
@farmer_required
def ai_price_suggest():
    crop_name = request.args.get('crop_name','')
    category_id = request.args.get('category_id','')
    category_name = ''
    if category_id:
        cat = Category.query.get(category_id)
        if cat: category_name = cat.name
    mandi_rates = MandiRate.query.filter(MandiRate.crop_name.ilike(f'%{crop_name}%')).all()
    suggestion = get_price_suggestion(crop_name, category_name, current_user.city or 'India', mandi_rates)
    return jsonify(suggestion or {})


@farmer.route('/orders/<int:order_id>/transport', methods=['GET', 'POST'])
@login_required
@farmer_required
def book_transport(order_id):
    order = Order.query.filter_by(id=order_id, farmer_id=current_user.id).first_or_404()
    from models.order import TransportBooking
    from utils.helpers import TRANSPORT_RATES, calculate_transport_cost

    if request.method == 'POST':
        transport_type = request.form.get('transport_type')
        pickup_city = request.form.get('pickup_city', '').strip()
        delivery_city = request.form.get('delivery_city', '').strip()
        distance_km = float(request.form.get('distance_km', 50))
        transporter_name = request.form.get('transporter_name', '').strip()
        transporter_phone = request.form.get('transporter_phone', '').strip()
        delivery_charge = float(request.form.get('delivery_charge', 0))
        cost = calculate_transport_cost(distance_km, transport_type)

        booking = TransportBooking(
            order_id=order_id, buyer_id=order.buyer_id,
            transport_type=transport_type, pickup_city=pickup_city,
            delivery_city=delivery_city, distance_km=distance_km,
            estimated_cost=cost, transporter_name=transporter_name,
            transporter_phone=transporter_phone
        )
        db.session.add(booking)
        db.session.commit()
        flash(f'Transport booked! Cost: ₹{cost} 🚛', 'success')
        return redirect(url_for('farmer.orders'))

    buyer = User.query.get(order.buyer_id)
    from utils.helpers import TRANSPORT_RATES
    return render_template('farmer/book_transport.html', order=order,
                           buyer=buyer, transport_rates=TRANSPORT_RATES)


@farmer.route('/orders/<int:order_id>/delivery-request/<action>', methods=['POST'])
@login_required
@farmer_required
def respond_delivery_request(order_id, action):
    order = Order.query.filter_by(id=order_id, farmer_id=current_user.id).first_or_404()
    buyer = User.query.get(order.buyer_id)

    if action == 'accept':
        order.delivery_request_status = 'accepted'
        db.session.commit()
        try:
            from flask_mail import Message
            from extensions import mail
            msg = Message(
                subject=f'Delivery Accepted - Order #{order.id} - KisanBazaar',
                recipients=[buyer.email],
                body=f"Hello {buyer.name},\n\nFarmer has accepted your delivery request for Order #{order.id}!\n\nDelivery Address: {order.delivery_address}\n\n- KisanBazaar Team"
            )
            mail.send(msg)
        except: pass
        flash('Delivery request accepted! ✅', 'success')

    elif action == 'reject':
        order.delivery_request_status = 'rejected'
        db.session.commit()
        try:
            from flask_mail import Message
            from extensions import mail
            msg = Message(
                subject=f'Delivery Rejected - Order #{order.id} - KisanBazaar',
                recipients=[buyer.email],
                body=f"Hello {buyer.name},\n\nFarmer cannot deliver Order #{order.id}. Please arrange your own transport.\n\n- KisanBazaar Team"
            )
            mail.send(msg)
        except: pass
        flash('Delivery request rejected. ❌', 'info')

    return redirect(url_for('farmer.orders'))


@farmer.route('/profile', methods=['GET', 'POST'])
@login_required
@farmer_required
def profile():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if name:
            current_user.name = name
        phone = request.form.get('phone', '').strip()
        if phone:
            current_user.phone = phone
        current_user.city = request.form.get('city', current_user.city or '').strip()
        current_user.state = request.form.get('state', current_user.state)
        current_user.address = request.form.get('address', current_user.address or '').strip()

        if 'profile_pic' in request.files and request.files['profile_pic'].filename:
            pic = save_profile_pic(request.files['profile_pic'])
            if pic:
                current_user.profile_pic = pic

        db.session.commit()
        flash('Profile updated successfully! ✅', 'success')
        return redirect(url_for('farmer.profile'))

    return render_template('farmer/profile.html', states=INDIAN_STATES)