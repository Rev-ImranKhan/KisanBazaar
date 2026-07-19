from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from extensions import db
from models.user import User
from utils.email import send_otp_email, verify_otp

auth = Blueprint('auth', __name__)

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        name = request.form.get('name','').strip()
        email = request.form.get('email','').strip().lower()
        password = request.form.get('password','')
        confirm_password = request.form.get('confirm_password','')
        role = request.form.get('role','buyer')
        phone = request.form.get('phone','').strip()
        city = request.form.get('city','').strip()
        state = request.form.get('state','').strip()

        if not all([name, email, password]):
            flash('Please fill all required fields.', 'danger')
            return render_template('auth/register.html')
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/register.html')
        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('auth/register.html')
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'warning')
            return redirect(url_for('auth.login'))

        user = User(name=name, email=email, role=role, phone=phone, city=city, state=state)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        try:
            send_otp_email(user, 'register')
            session['verify_user_id'] = user.id
            flash('OTP sent to your email.', 'info')
            return redirect(url_for('auth.verify_otp_page'))
        except Exception as e:
            flash(f'Could not send OTP: {str(e)}', 'danger')
    return render_template('auth/register.html')


@auth.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp_page():
    user_id = session.get('verify_user_id')
    if not user_id:
        return redirect(url_for('auth.register'))
    user = User.query.get(user_id)
    if not user:
        return redirect(url_for('auth.register'))
    if request.method == 'POST':
        otp_code = request.form.get('otp','').strip()
        success, message = verify_otp(user, otp_code, 'register')
        if success:
            user.is_verified = True
            db.session.commit()
            session.pop('verify_user_id', None)
            login_user(user)
            flash(f'Welcome to KisanBazaar 🌾', 'success')
            return redirect(url_for('main.dashboard'))
        else:
            flash(message, 'danger')
    return render_template('auth/verify_otp.html', email=user.email)


@auth.route('/resend-otp')
def resend_otp():
    user_id = session.get('verify_user_id')
    if not user_id:
        return redirect(url_for('auth.register'))
    user = User.query.get(user_id)
    if user:
        try:
            send_otp_email(user, 'register')
            flash('New OTP sent.', 'info')
        except Exception as e:
            flash(f'Could not send OTP: {str(e)}', 'danger')
    return redirect(url_for('auth.verify_otp_page'))


@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    if request.method == 'POST':
        email = request.form.get('email','').strip().lower()
        password = request.form.get('password','')
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash('Invalid email or password.', 'danger')
            return render_template('auth/login.html')
        if not user.is_verified:
            session['verify_user_id'] = user.id
            try: send_otp_email(user, 'register')
            except Exception as e:
                print("OTP error at login:", str(e))
            return redirect(url_for('auth.verify_otp_page'))
        if not user.is_active:
            flash('Account suspended. Contact admin.', 'danger')
            return render_template('auth/login.html')
        login_user(user, remember=bool(request.form.get('remember')))
        flash(f'Welcome back, {user.name}! 👋', 'success')
        return redirect(request.args.get('next') or url_for('main.dashboard'))
    return render_template('auth/login.html')


@auth.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email','').strip().lower()
        user = User.query.filter_by(email=email).first()
        if user:
            try:
                send_otp_email(user, 'reset_password')
                session['reset_user_id'] = user.id
                flash('OTP sent to your email.', 'info')
                return redirect(url_for('auth.reset_password'))
            except Exception as e:
                flash(f'Could not send OTP: {str(e)}', 'danger')
        else:
            flash('No account found with this email.', 'danger')
    return render_template('auth/forgot_password.html')


@auth.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    user_id = session.get('reset_user_id')
    if not user_id:
        return redirect(url_for('auth.forgot_password'))
    user = User.query.get(user_id)
    if request.method == 'POST':
        otp_code = request.form.get('otp','').strip()
        new_password = request.form.get('new_password','')
        confirm_password = request.form.get('confirm_password','')
        if new_password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/reset_password.html')
        success, message = verify_otp(user, otp_code, 'reset_password')
        if success:
            user.set_password(new_password)
            db.session.commit()
            session.pop('reset_user_id', None)
            flash('Password reset successfully!', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash(message, 'danger')
    return render_template('auth/reset_password.html')


@auth.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('main.index'))
