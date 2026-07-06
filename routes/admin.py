from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from extensions import db
from models.user import User
from models.crop import Crop, Category, MandiRate, MandiRateHistory
from models.order import Order
from functools import wraps
from datetime import datetime, date

admin = Blueprint('admin', __name__, url_prefix='/admin')

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if current_user.role != 'admin':
            flash('Access denied.', 'danger')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated


@admin.route('/dashboard')
@login_required
@admin_required
def dashboard():
    return render_template('admin/dashboard.html',
        total_users=User.query.count(),
        total_farmers=User.query.filter_by(role='farmer').count(),
        total_buyers=User.query.filter_by(role='buyer').count(),
        total_crops=Crop.query.count(),
        total_orders=Order.query.count(),
        recent_orders=Order.query.order_by(Order.created_at.desc()).limit(10).all()
    )


@admin.route('/users')
@login_required
@admin_required
def users():
    role_filter = request.args.get('role','all')
    query = User.query
    if role_filter != 'all':
        query = query.filter_by(role=role_filter)
    return render_template('admin/users.html', users=query.order_by(User.created_at.desc()).all(), role_filter=role_filter)


@admin.route('/users/toggle/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    flash(f'User {user.name} {"activated" if user.is_active else "suspended"}.', 'info')
    return redirect(url_for('admin.users'))


@admin.route('/categories', methods=['GET', 'POST'])
@login_required
@admin_required
def categories():
    if request.method == 'POST':
        name = request.form.get('name','').strip()
        if name and not Category.query.filter_by(name=name).first():
            db.session.add(Category(name=name))
            db.session.commit()
            flash(f'Category "{name}" added!', 'success')
        else:
            flash('Category already exists.', 'warning')
    return render_template('admin/categories.html', categories=Category.query.all())


@admin.route('/categories/delete/<int:cat_id>', methods=['POST'])
@login_required
@admin_required
def delete_category(cat_id):
    cat = Category.query.get_or_404(cat_id)
    db.session.delete(cat)
    db.session.commit()
    flash('Category deleted.', 'info')
    return redirect(url_for('admin.categories'))


@admin.route('/mandi-rates', methods=['GET', 'POST'])
@login_required
@admin_required
def mandi_rates():
    if request.method == 'POST':
        crop_name = request.form.get('crop_name','').strip()
        city = request.form.get('city','').strip()
        rate = request.form.get('rate_per_kg')
        if all([crop_name, city, rate]):
            # Update current rate
            existing = MandiRate.query.filter_by(crop_name=crop_name, city=city).first()
            if existing:
                existing.rate_per_kg = float(rate)
                existing.updated_at = datetime.utcnow()
            else:
                db.session.add(MandiRate(crop_name=crop_name, city=city, rate_per_kg=float(rate)))

            # Save to history for chart
            today = date.today()
            hist = MandiRateHistory.query.filter_by(crop_name=crop_name, city=city, date=today).first()
            if hist:
                hist.rate_per_kg = float(rate)
            else:
                db.session.add(MandiRateHistory(crop_name=crop_name, city=city, rate_per_kg=float(rate), date=today))

            db.session.commit()
            flash('Mandi rate updated!', 'success')

    rates = MandiRate.query.order_by(MandiRate.updated_at.desc()).all()
    return render_template('admin/mandi_rates.html', rates=rates)


@admin.route('/mandi-rates/delete/<int:rate_id>', methods=['POST'])
@login_required
@admin_required
def delete_mandi_rate(rate_id):
    rate = MandiRate.query.get_or_404(rate_id)
    db.session.delete(rate)
    db.session.commit()
    flash('Rate deleted.', 'info')
    return redirect(url_for('admin.mandi_rates'))


@admin.route('/orders')
@login_required
@admin_required
def orders():
    return render_template('admin/orders.html', orders=Order.query.order_by(Order.created_at.desc()).all())
