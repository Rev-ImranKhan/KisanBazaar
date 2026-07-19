import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'kisanbazaar-secret-key-2024'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///kisanbazaar.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_USERNAME')

    GROQ_API_KEY = os.environ.get('GROQ_API_KEY')

    BREVO_API_KEY = os.environ.get('BREVO_API_KEY')
    MAIL_SENDER_EMAIL = os.environ.get('MAIL_SENDER_EMAIL')

    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'uploads', 'crops')
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}