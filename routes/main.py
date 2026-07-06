from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user
from models.crop import Crop, Category

main = Blueprint('main', __name__)

@main.route('/')
def index():
    categories = Category.query.all()
    recent_crops = Crop.query.filter_by(is_active=True).order_by(Crop.created_at.desc()).limit(8).all()
    return render_template('index.html', categories=categories, recent_crops=recent_crops)

@main.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'admin':
        return redirect(url_for('admin.dashboard'))
    elif current_user.role == 'farmer':
        return redirect(url_for('farmer.dashboard'))
    else:
        return redirect(url_for('buyer.dashboard'))
