from flask import Flask
from config import Config
from extensions import db, login_manager, mail


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        from models.user import User
        return User.query.get(int(user_id))

    from routes.auth import auth
    from routes.main import main
    from routes.farmer import farmer
    from routes.buyer import buyer
    from routes.admin import admin

    app.register_blueprint(auth)
    app.register_blueprint(main)
    app.register_blueprint(farmer)
    app.register_blueprint(buyer)
    app.register_blueprint(admin)

    with app.app_context():
        db.create_all()
        seed_data()

    return app


def seed_data():
    from models.user import User
    from models.crop import Category, MandiRate, MandiRateHistory
    from datetime import date, timedelta

    if not User.query.filter_by(email='admin@kisanbazaar.com').first():
        admin = User(name='Admin', email='admin@kisanbazaar.com', role='admin', is_verified=True, city='Delhi', state='Delhi')
        admin.set_password('admin123')
        db.session.add(admin)

    for cat_name in ['Vegetables','Fruits','Grains','Pulses','Spices','Dairy','Other']:
        if not Category.query.filter_by(name=cat_name).first():
            db.session.add(Category(name=cat_name))

    # Sample mandi rates with history for charts
    sample_rates = [
        ('Tomato', 'Pune', [22, 24, 21, 25, 23, 26, 24]),
        ('Onion', 'Nashik', [18, 19, 20, 18, 21, 20, 22]),
        ('Wheat', 'Delhi', [27, 28, 27, 29, 28, 30, 29]),
        ('Rice', 'Hyderabad', [35, 36, 34, 37, 35, 38, 36]),
        ('Potato', 'Agra', [15, 16, 14, 17, 15, 16, 17]),
    ]
    for crop_name, city, rates in sample_rates:
        if not MandiRate.query.filter_by(crop_name=crop_name, city=city).first():
            db.session.add(MandiRate(crop_name=crop_name, city=city, rate_per_kg=rates[-1]))
        today = date.today()
        for i, rate in enumerate(rates):
            d = today - timedelta(days=6-i)
            if not MandiRateHistory.query.filter_by(crop_name=crop_name, city=city, date=d).first():
                db.session.add(MandiRateHistory(crop_name=crop_name, city=city, rate_per_kg=rate, date=d))

    db.session.commit()


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
