from flask import Flask, render_template, redirect, url_for, request, flash, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_mail import Mail, Message
from models import db, User, Product
from config import Config
from datetime import datetime, timedelta
import random
import string

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
mail = Mail(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Create DB tables if not exist
with app.app_context():
    db.create_all()

@app.route('/')
@login_required
def index():
    categories = [
        "Mobiles", "AirPods", "Back Covers", "Chargers", "Wires",
        "Bluetooth Adapters", "Power Banks", "Smart Watches", "Speakers",
        "Memory Cards", "Pen Drives", "Tripods", "Selfie Sticks"
    ]
    products = Product.query.order_by(Product.created_at.desc()).all()
    return render_template('user/index.html', products=products, categories=categories)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        identifier = request.form.get('identifier') # Username, Email or Phone
        password = request.form.get('password')
        
        user = User.query.filter(
            (User.username == identifier) | 
            (User.email == identifier) | 
            (User.phone == identifier)
        ).first()
        
        if user and user.check_password(password):
            login_user(user)
            flash(f'Welcome back, {user.username}!', 'success')
            return redirect(url_for('index'))
        
        flash('Invalid credentials. Please try again.', 'error')
    
    return render_template('user/login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        phone = request.form.get('phone')
        password = request.form.get('password')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
        elif User.query.filter_by(email=email).first():
            flash('Email already registered', 'error')
        else:
            new_user = User(username=username, email=email, phone=phone)
            new_user.set_password(password)
            db.session.add(new_user)
            db.session.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
            
    return render_template('user/register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        identifier = request.form.get('identifier', '').strip()
        user = User.query.filter(
            (db.func.lower(User.email) == identifier.lower()) | 
            (User.phone == identifier)
        ).first()
        
        if user:
            otp = ''.join(random.choices(string.digits, k=6))
            user.otp = otp
            user.otp_expiry = datetime.utcnow() + timedelta(minutes=5)
            db.session.commit()
            
            session['reset_user_id'] = user.id # Crucial for retrieval
            
            # Crucial: Always flash OTP in DEMO MODE so the user can see it for testing
            if app.config.get('DEMO_MODE'):
                flash(f'DEBUG: Your Reset OTP is {otp}', 'info')
                print(f"DEBUG: OTP for {user.username} is {otp}")

            if '@' in identifier or user.email == identifier:
                # Real Email - Check if password is placeholder
                if app.config.get('MAIL_PASSWORD') == 'your8charpwd':
                    flash('SMTP Error: Please update the MAIL_PASSWORD in config.py with your App Password.', 'danger')
                    print("ERROR: MAIL_PASSWORD is still the placeholder.")
                    return redirect(url_for('verify_otp'))
                
                try:
                    msg = Message('Sanker Mobiles - Password Reset Request',
                                 recipients=[user.email])
                    msg.body = f'''Hello {user.username},

We received a request to reset the password for your Sanker Mobiles account.

Your Verification Code (OTP) is: {otp}

This code will expire in 5 minutes. 

If you did not request this change, you can safely ignore this email. Your password will remain unchanged.

Thank you for choosing Sanker Mobiles!

Sincerely,
The Sanker Mobiles Support Team'''
                    mail.send(msg)
                    flash(f'Professional OTP email sent to: {user.email}', 'success')
                except Exception as e:
                    error_msg = str(e)
                    print(f"ERROR: SMTP Failure: {error_msg}")
                    flash(f'Could not send email. Error: {error_msg}', 'danger')
                return redirect(url_for('verify_otp'))
            else:
                # Phone Simulation
                flash(f'OTP simulation sent to your phone number {user.phone}.', 'success')
                return redirect(url_for('verify_otp'))
        else:
            flash(f'Identifier "{identifier}" not found. Please check your spelling.', 'error')
            
    return render_template('user/forgot.html')

@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    user_id = session.get('reset_user_id')
    if not user_id:
        return redirect(url_for('forgot_password'))
        
    if request.method == 'POST':
        otp = request.form.get('otp')
        user = User.query.get(user_id)
        
        if user and user.otp == otp and user.otp_expiry > datetime.utcnow():
            flash('OTP Verified! Create your new password.', 'success')
            return redirect(url_for('reset_password'))
        else:
            flash('Invalid or expired OTP', 'error')
            
    return render_template('user/verify_otp.html')

@app.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    user_id = session.get('reset_user_id')
    if not user_id:
        return redirect(url_for('forgot_password'))
        
    if request.method == 'POST':
        password = request.form.get('password')
        user = User.query.get(user_id)
        
        if user:
            user.set_password(password)
            user.otp = None
            user.otp_expiry = None
            db.session.commit()
            session.pop('reset_user_id', None)
            flash('Password reset successful! Please login.', 'success')
            return redirect(url_for('login'))
            
    return render_template('user/reset.html')

if __name__ == '__main__':
    app.run(port=5000, debug=True)
