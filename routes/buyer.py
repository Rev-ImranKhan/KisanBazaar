from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from extensions import db
from models.crop import Crop, Category, MandiRate, MandiRateHistory
from models.order import Order, OrderItem, Cart, Review, NegotiationRequest, TransportBooking
from models.user import User
from utils.email import send_order_email, send_negotiation_email
from utils.helpers import INDIAN_STATES, TRANSPORT_RATES, calculate_transport_cost
from utils.ai_helpers import get_ai_chatbot_response
from functools import wraps
import os, uuid
from werkzeug.utils import secure_filename

buyer = Blueprint('buyer', __name__, url_prefix='/buyer')

def buyer_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if current_user.role != 'buyer':
            flash('Access denied.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated


def save_profile_pic(file):
    if file and file.filename:
        filename = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
        upload_path = os.path.join('static', 'uploads', 'profiles')
        os.makedirs(upload_path, exist_ok=True)
        file.save(os.path.join(upload_path, filename))
        return filename
    return None


@buyer.route('/dashboard')
@login_required
@buyer_required
def dashboard():
    orders = Order.query.filter_by(buyer_id=current_user.id).order_by(Order.created_at.desc()).limit(5).all()
    cart_count = Cart.query.filter_by(buyer_id=current_user.id).count()
    total_spent = sum(o.total_amount for o in Order.query.filter_by(buyer_id=current_user.id, status='delivered').all())
    pending_negotiations = NegotiationRequest.query.filter_by(buyer_id=current_user.id, status='countered').count()
    return render_template('buyer/dashboard.html', orders=orders, cart_count=cart_count,
                           total_spent=total_spent, pending_negotiations=pending_negotiations)


@buyer.route('/browse')
def browse():
    category_id = request.args.get('category')
    city = request.args.get('city','').strip()
    state = request.args.get('state','').strip()
    min_price = request.args.get('min_price')
    max_price = request.args.get('max_price')

    query = Crop.query.filter_by(is_active=True)
    if category_id: query = query.filter_by(category_id=int(category_id))
    if city: query = query.filter(Crop.city.ilike(f'%{city}%'))
    if state: query = query.filter_by(state=state)
    if min_price: query = query.filter(Crop.price_per_kg >= float(min_price))
    if max_price: query = query.filter(Crop.price_per_kg <= float(max_price))

    crops = query.order_by(Crop.created_at.desc()).all()
    categories = Category.query.all()

    for crop in crops:
        mandi = MandiRate.query.filter(
            MandiRate.crop_name.ilike(f'%{crop.name}%'),
            MandiRate.city.ilike(f'%{crop.city}%')
        ).first()
        crop.mandi_rate = mandi.rate_per_kg if mandi else None

    return render_template('buyer/browse.html', crops=crops, categories=categories, states=INDIAN_STATES)


@buyer.route('/crop/<int:crop_id>')
def crop_detail(crop_id):
    crop = Crop.query.get_or_404(crop_id)
    farmer = User.query.get(crop.farmer_id)
    mandi = MandiRate.query.filter(MandiRate.crop_name.ilike(f'%{crop.name}%')).first()

    history = MandiRateHistory.query.filter(
        MandiRateHistory.crop_name.ilike(f'%{crop.name}%')
    ).order_by(MandiRateHistory.date.desc()).limit(7).all()
    history_labels = [str(h.date) for h in reversed(history)]
    history_data = [h.rate_per_kg for h in reversed(history)]

    reviews = Review.query.filter_by(farmer_id=crop.farmer_id).order_by(Review.created_at.desc()).limit(5).all()
    return render_template('buyer/crop_detail.html', crop=crop, farmer=farmer, mandi=mandi,
                           reviews=reviews, history_labels=history_labels, history_data=history_data)


@buyer.route('/cart')
@login_required
@buyer_required
def cart():
    cart_items = Cart.query.filter_by(buyer_id=current_user.id).all()
    total = sum(
        (item.negotiated_price or item.crop.price_per_kg) * item.quantity
        for item in cart_items
    )
    return render_template('buyer/cart.html', cart_items=cart_items, total=total)


@buyer.route('/cart/add/<int:crop_id>', methods=['POST'])
@login_required
@buyer_required
def add_to_cart(crop_id):
    crop = Crop.query.get_or_404(crop_id)
    quantity = float(request.form.get('quantity', 1))
    negotiated_price = request.form.get('negotiated_price')

    existing = Cart.query.filter_by(buyer_id=current_user.id, crop_id=crop_id).first()
    if existing:
        existing.quantity += quantity
    else:
        cart_item = Cart(buyer_id=current_user.id, crop_id=crop_id, quantity=quantity,
                         negotiated_price=float(negotiated_price) if negotiated_price else None)
        db.session.add(cart_item)
    db.session.commit()
    flash(f'{crop.name} added to cart! 🛒', 'success')
    return redirect(url_for('buyer.browse'))


@buyer.route('/cart/remove/<int:item_id>', methods=['POST'])
@login_required
@buyer_required
def remove_from_cart(item_id):
    item = Cart.query.filter_by(id=item_id, buyer_id=current_user.id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    flash('Item removed.', 'info')
    return redirect(url_for('buyer.cart'))


@buyer.route('/checkout', methods=['GET', 'POST'])
@login_required
@buyer_required
def checkout():
    cart_items = Cart.query.filter_by(buyer_id=current_user.id).all()
    if not cart_items:
        flash('Cart is empty.', 'warning')
        return redirect(url_for('buyer.browse'))

    total = sum((item.negotiated_price or item.crop.price_per_kg) * item.quantity for item in cart_items)

    if request.method == 'POST':
        delivery_type = request.form.get('delivery_type', 'self_pickup')
        delivery_address = request.form.get('delivery_address','').strip()

        if delivery_type == 'farmer_delivery' and not delivery_address:
            flash('Please provide delivery address.', 'danger')
            return render_template('buyer/checkout.html', cart_items=cart_items, total=total)

        farmer_items = {}
        for item in cart_items:
            fid = item.crop.farmer_id
            if fid not in farmer_items:
                farmer_items[fid] = []
            farmer_items[fid].append(item)

        for farmer_id, items in farmer_items.items():
            order_total = sum((i.negotiated_price or i.crop.price_per_kg) * i.quantity for i in items)
            order = Order(
                buyer_id=current_user.id,
                farmer_id=farmer_id,
                total_amount=order_total,
                delivery_address=delivery_address or ('Self Pickup' if delivery_type == 'self_pickup' else 'Buyer Transport'),
                delivery_request_status='requested' if delivery_type == 'farmer_delivery' else None
            )
            db.session.add(order)
            db.session.flush()

            for item in items:
                order_item = OrderItem(
                    order_id=order.id, crop_id=item.crop_id,
                    quantity=item.quantity,
                    price_at_purchase=item.negotiated_price or item.crop.price_per_kg
                )
                db.session.add(order_item)
                item.crop.quantity_available -= item.quantity

            try: send_order_email(order, 'placed')
            except: pass

        Cart.query.filter_by(buyer_id=current_user.id).delete()
        db.session.commit()
        flash('Order placed! 🎉', 'success')
        return redirect(url_for('buyer.my_orders'))

    return render_template('buyer/checkout.html', cart_items=cart_items, total=total)


@buyer.route('/orders')
@login_required
@buyer_required
def my_orders():
    orders = Order.query.filter_by(buyer_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template('buyer/orders.html', orders=orders)


@buyer.route('/orders/<int:order_id>')
@login_required
@buyer_required
def order_detail(order_id):
    order = Order.query.filter_by(id=order_id, buyer_id=current_user.id).first_or_404()
    existing_review = Review.query.filter_by(order_id=order_id, buyer_id=current_user.id).first()
    return render_template('buyer/order_detail.html', order=order, existing_review=existing_review)


@buyer.route('/orders/<int:order_id>/review', methods=['POST'])
@login_required
@buyer_required
def submit_review(order_id):
    order = Order.query.filter_by(id=order_id, buyer_id=current_user.id).first_or_404()
    if order.status != 'delivered':
        flash('Only delivered orders can be reviewed.', 'warning')
        return redirect(url_for('buyer.order_detail', order_id=order_id))
    if Review.query.filter_by(order_id=order_id, buyer_id=current_user.id).first():
        flash('Already reviewed.', 'warning')
        return redirect(url_for('buyer.order_detail', order_id=order_id))
    review = Review(
        buyer_id=current_user.id, farmer_id=order.farmer_id,
        order_id=order_id, rating=int(request.form.get('rating', 5)),
        comment=request.form.get('comment','').strip()
    )
    db.session.add(review)
    db.session.commit()
    flash('Review submitted! ⭐', 'success')
    return redirect(url_for('buyer.order_detail', order_id=order_id))


@buyer.route('/negotiate/<int:crop_id>', methods=['GET', 'POST'])
@login_required
@buyer_required
def negotiate(crop_id):
    crop = Crop.query.get_or_404(crop_id)
    if request.method == 'POST':
        buyer_price = float(request.form.get('buyer_price'))
        quantity = float(request.form.get('quantity', 1))
        message = request.form.get('message','').strip()

        neg = NegotiationRequest(
            crop_id=crop_id, buyer_id=current_user.id,
            farmer_id=crop.farmer_id, quantity=quantity,
            buyer_price=buyer_price, message=message
        )
        db.session.add(neg)
        db.session.commit()
        try: send_negotiation_email(neg, 'new_request')
        except: pass
        flash('Negotiation request sent! 💬', 'success')
        return redirect(url_for('buyer.my_negotiations'))

    return render_template('buyer/negotiate.html', crop=crop)


@buyer.route('/negotiations')
@login_required
@buyer_required
def my_negotiations():
    negs = NegotiationRequest.query.filter_by(buyer_id=current_user.id).order_by(NegotiationRequest.created_at.desc()).all()
    return render_template('buyer/negotiations.html', negotiations=negs)


@buyer.route('/negotiations/<int:neg_id>/respond', methods=['POST'])
@login_required
@buyer_required
def respond_negotiation(neg_id):
    neg = NegotiationRequest.query.filter_by(id=neg_id, buyer_id=current_user.id).first_or_404()
    action = request.form.get('action')
    if action == 'accept_counter':
        neg.status = 'accepted'
        neg.final_price = neg.counter_price
        db.session.commit()
        flash('Counter offer accepted!', 'success')
    elif action == 'reject':
        neg.status = 'rejected'
        db.session.commit()
        flash('Negotiation rejected.', 'info')
    return redirect(url_for('buyer.my_negotiations'))


@buyer.route('/negotiations/<int:neg_id>/add-to-cart', methods=['POST'])
@login_required
@buyer_required
def add_negotiated_to_cart(neg_id):
    neg = NegotiationRequest.query.filter_by(id=neg_id, buyer_id=current_user.id, status='accepted').first_or_404()
    existing = Cart.query.filter_by(buyer_id=current_user.id, crop_id=neg.crop_id).first()
    if existing:
        existing.quantity += neg.quantity
        existing.negotiated_price = neg.final_price
    else:
        cart_item = Cart(buyer_id=current_user.id, crop_id=neg.crop_id,
                         quantity=neg.quantity, negotiated_price=neg.final_price)
        db.session.add(cart_item)
    db.session.commit()
    flash(f'Added to cart at Rs.{neg.final_price}! 🛒', 'success')
    return redirect(url_for('buyer.cart'))


@buyer.route('/orders/<int:order_id>/transport', methods=['GET', 'POST'])
@login_required
@buyer_required
def book_transport(order_id):
    order = Order.query.filter_by(id=order_id, buyer_id=current_user.id).first_or_404()

    if request.method == 'POST':
        transport_type = request.form.get('transport_type')
        pickup_city = request.form.get('pickup_city','').strip()
        delivery_city = request.form.get('delivery_city','').strip()
        distance_km = float(request.form.get('distance_km', 50))
        transporter_name = request.form.get('transporter_name','').strip()
        transporter_phone = request.form.get('transporter_phone','').strip()
        cost = calculate_transport_cost(distance_km, transport_type)

        booking = TransportBooking(
            order_id=order_id, buyer_id=current_user.id,
            transport_type=transport_type, pickup_city=pickup_city,
            delivery_city=delivery_city, distance_km=distance_km,
            estimated_cost=cost, transporter_name=transporter_name,
            transporter_phone=transporter_phone
        )
        db.session.add(booking)
        db.session.commit()
        flash(f'Transport booked! Rs.{cost} 🚛', 'success')
        return redirect(url_for('buyer.order_detail', order_id=order_id))

    farmer = User.query.get(order.farmer_id)
    return render_template('buyer/book_transport.html', order=order, farmer=farmer,
                           transport_rates=TRANSPORT_RATES, states=INDIAN_STATES)


@buyer.route('/chatbot', methods=['POST'])
def chatbot():
    user_message = request.json.get('message','')
    if not user_message:
        return jsonify({'response': 'Please send a message!'})

    crop_count = Crop.query.filter_by(is_active=True).count()
    recent_crops = Crop.query.filter_by(is_active=True).limit(5).all()
    mandi_rates = MandiRate.query.limit(10).all()

    context = f"Platform has {crop_count} active crop listings.\n"
    context += "Recent crops: " + ", ".join([f"{c.name} Rs.{c.price_per_kg}/kg in {c.city}" for c in recent_crops]) + "\n"
    if mandi_rates:
        context += "Mandi rates: " + ", ".join([f"{m.crop_name} Rs.{m.rate_per_kg}/kg in {m.city}" for m in mandi_rates])

    response = get_ai_chatbot_response(user_message, context)
    return jsonify({'response': response})


@buyer.route('/orders/<int:order_id>/mark-received', methods=['POST'])
@login_required
@buyer_required
def mark_received(order_id):
    order = Order.query.filter_by(id=order_id, buyer_id=current_user.id).first_or_404()
    if order.status == 'dispatched':
        order.status = 'delivered'
        db.session.commit()
        try:
            from flask_mail import Message
            from extensions import mail
            farmer = User.query.get(order.farmer_id)
            msg = Message(
                subject=f'Order #{order.id} Delivered - KisanBazaar',
                recipients=[farmer.email],
                body=f"Hello {farmer.name},\n\nBuyer confirmed Order #{order.id} delivered!\n\nAmount: Rs.{order.total_amount}\n\n- KisanBazaar Team"
            )
            mail.send(msg)
        except: pass
        flash('Order received confirmed! ✅', 'success')
    return redirect(url_for('buyer.order_detail', order_id=order_id))


@buyer.route('/profile', methods=['GET', 'POST'])
@login_required
@buyer_required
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
        return redirect(url_for('buyer.profile'))

    return render_template('buyer/profile.html', states=INDIAN_STATES)