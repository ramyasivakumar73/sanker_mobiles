import os

class Config:
    # Secret Key for sessions
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'sanker-mobiles-secret-key-12345'
    
    # Database configuration
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    # On Render, if using Postgres, DATABASE_URL will be provided. 
    # Otherwise, it falls back to the local SQLite database.
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(BASE_DIR, 'database.db')
    
    # In Render, fixed SQLite databases don't persist unless using Disks.
    # If the URL starts with 'postgres://', we fix it for SQLAlchemy 1.4+
    if SQLALCHEMY_DATABASE_URI.startswith("postgres://"):
        SQLALCHEMY_DATABASE_URI = SQLALCHEMY_DATABASE_URI.replace("postgres://", "postgresql://", 1)

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Flask-Mail configuration (Gmail OTP)
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME') or 'ramyasivakumar0703@gmail.com'
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD') or 'lalc kmgd dtvb nlmh'
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_USERNAME') or 'ramyasivakumar0703@gmail.com'
    
    # OTP Demo Mode (Set to False for real email sending)
    DEMO_MODE = os.environ.get('DEMO_MODE', 'False').lower() == 'true'
    
    # Upload configurations
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static/images')
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

