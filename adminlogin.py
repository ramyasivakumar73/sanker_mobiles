from flask import Flask, render_template, redirect, url_for, request, flash, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_mail import Mail, Message
from models import db, Admin, Product
from config import Config
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
import os
import random
import string

app = Flask(__name__)
app.config.from_object(Config)

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db.init_app(app)
mail = Mail(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return Admin.query.get(int(user_id))

@app.context_processor
def inject_admin_flag():
    return dict(is_admin=True)

# Create DB and Admin if not exists
with app.app_context():
    db.create_all()
    if not Admin.query.filter_by(username='admin').first():
        admin = Admin(username='admin', email='admin@sankermobiles.com', phone='9876543210')
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        admin = Admin.query.filter_by(username=username).first()
        if admin and admin.check_password(password):
            login_user(admin)
            return redirect(url_for('dashboard'))
        flash('Invalid username or password', 'error')
    return render_template('admin/login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        identifier = request.form.get('identifier', '').strip()
        admin = Admin.query.filter(
            (db.func.lower(Admin.email) == identifier.lower()) | 
            (Admin.phone == identifier) |
            (Admin.username == identifier)
        ).first()
        
        if admin:
            if not admin.email and not admin.phone:
                flash('This admin account has no email or phone associated. Contact system administrator.', 'error')
                return redirect(url_for('login'))

            otp = ''.join(random.choices(string.digits, k=6))
            admin.otp = otp
            admin.otp_expiry = datetime.utcnow() + timedelta(minutes=5)
            db.session.commit()
            
            session['admin_reset_id'] = admin.id
            
            if app.config.get('DEMO_MODE'):
                flash(f'DEBUG: Admin Reset OTP is {otp}', 'info')
                print(f"DEBUG: Admin OTP for {admin.username} is {otp}")

            # Try to send email if identifier looks like one or admin has one
            target_email = admin.email if admin.email else (identifier if '@' in identifier else None)
            
            if target_email:
                # Real Email - Check if password is placeholder
                if app.config.get('MAIL_PASSWORD') == 'your8charpwd':
                    flash('SMTP Error: Please update the MAIL_PASSWORD in config.py with your App Password.', 'danger')
                    print("ERROR: Admin MAIL_PASSWORD is still the placeholder.")
                    return redirect(url_for('verify_otp'))

                try:
                    msg = Message('[URGENT] Sanker Mobiles - Admin Security OTP',
                                 recipients=[target_email])
                    msg.body = f'''Dear Admin {admin.username},

A request has been initiated to reset the password for your Sanker Mobiles Administrative account.

Your Security Verification Code (OTP) is: {otp}

This code is valid for the next 5 minutes. 

IMPORTANT SECURITY NOTICE:
If you did not request this password reset, please contact the IT security department immediately. To protect your account, do not share this OTP with anyone.

Best Regards,
Sanker Mobiles Security System'''
                    mail.send(msg)
                    flash(f'Professional OTP email sent to admin: {target_email}', 'success')
                except Exception as e:
                    print(f"ERROR: Admin SMTP Failure: {e}")
                    flash(f'Could not send email. Error: {str(e)}', 'danger')
                return redirect(url_for('verify_otp'))
            else:
                # Phone Simulation
                flash(f'OTP simulation sent to admin phone {admin.phone}.', 'success')
                return redirect(url_for('verify_otp'))
        else:
            flash(f'Admin with details "{identifier}" not found.', 'error')
            
    return render_template('admin/forgot.html')

@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    admin_id = session.get('admin_reset_id')
    if not admin_id:
        return redirect(url_for('forgot_password'))
        
    if request.method == 'POST':
        otp = request.form.get('otp')
        admin = Admin.query.get(admin_id)
        
        if admin and admin.otp == otp and admin.otp_expiry > datetime.utcnow():
            flash('OTP Verified! Create your new admin password.', 'success')
            return redirect(url_for('reset_password'))
        else:
            flash('Invalid or expired OTP', 'error')
            
    return render_template('admin/verify_otp.html')

@app.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    admin_id = session.get('admin_reset_id')
    if not admin_id:
        return redirect(url_for('forgot_password'))
        
    if request.method == 'POST':
        password = request.form.get('password')
        admin = Admin.query.get(admin_id)
        
        if admin:
            admin.set_password(password)
            admin.otp = None
            admin.otp_expiry = None
            db.session.commit()
            session.pop('admin_reset_id', None)
            flash('Admin password reset successful! Please login.', 'success')
            return redirect(url_for('login'))
            
    return render_template('admin/reset.html')

@app.route('/register')
def register():
    return redirect(url_for('login'))

@app.route('/')
@app.route('/index')
@login_required
def index():
    return redirect(url_for('dashboard'))

@app.route('/dashboard')
@login_required
def dashboard():
    products = Product.query.order_by(Product.created_at.desc()).all()
    return render_template('admin/dashboard.html', products=products)

# --- HELPER FUNCTIONS ---
def safe_float(val, default=0.0):
    try:
        return float(val) if val and str(val).strip() else default
    except (ValueError, TypeError):
        return default

def safe_int(val, default=0):
    try:
        return int(val) if val and str(val).strip() else default
    except (ValueError, TypeError):
        return default

@app.route('/product/add', methods=['GET', 'POST'])
@login_required
def add_product():
    if request.method == 'POST':
        # Capture all form data
        name = request.form.get('name')
        brand = request.form.get('brand')
        price = safe_float(request.form.get('price'))
        discount = safe_float(request.form.get('discount'))
        fixed_discount = safe_float(request.form.get('fixed_discount'))
        description = request.form.get('description')
        category = request.form.get('category')
        material = request.form.get('material')
        size = request.form.get('size')
        color = request.form.get('color')
        shape = request.form.get('shape')
        weight = request.form.get('weight')
        quality = request.form.get('quality', 'New')
        stock = safe_int(request.form.get('stock'))
        warranty = request.form.get('warranty')

        # Handle Image
        image_url = request.form.get('image_url')
        file = request.files.get('file')
        
        if file and file.filename != '':
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            image_url = url_for('static', filename='images/' + filename)

        new_product = Product(
            name=name, brand=brand, price=price, discount=discount,
            fixed_discount=fixed_discount,
            description=description, category=category, material=material,
            size=size, color=color, shape=shape, weight=weight,
            quality=quality, stock=stock, warranty=warranty, image_url=image_url
        )
        db.session.add(new_product)
        db.session.commit()
        flash('Product added successfully!', 'success')
        return redirect(url_for('dashboard'))
    
    categories = [
        "Mobiles", "AirPods", "Back Covers", "Chargers", "Wires",
        "Bluetooth Adapters", "Power Banks", "Smart Watches", "Speakers",
        "Memory Cards", "Pen Drives", "Tripods", "Selfie Sticks"
    ]
    return render_template('admin/product_form.html', categories=categories, action="Add")

@app.route('/product/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_product(id):
    product = Product.query.get_or_404(id)
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.brand = request.form.get('brand')
        product.price = safe_float(request.form.get('price'))
        product.discount = safe_float(request.form.get('discount'))
        product.fixed_discount = safe_float(request.form.get('fixed_discount'))
        product.description = request.form.get('description')
        product.category = request.form.get('category')
        product.material = request.form.get('material')
        product.size = request.form.get('size')
        product.color = request.form.get('color')
        product.shape = request.form.get('shape')
        product.weight = request.form.get('weight')
        product.quality = request.form.get('quality')
        product.stock = safe_int(request.form.get('stock'))
        product.warranty = request.form.get('warranty')

        file = request.files.get('file')
        if file and file.filename != '':
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            product.image_url = url_for('static', filename='images/' + filename)
        elif request.form.get('image_url'):
            product.image_url = request.form.get('image_url')

        db.session.commit()
        flash('Product updated successfully!', 'success')
        return redirect(url_for('dashboard'))

    categories = [
        "Mobiles", "AirPods", "Back Covers", "Chargers", "Wires",
        "Bluetooth Adapters", "Power Banks", "Smart Watches", "Speakers",
        "Memory Cards", "Pen Drives", "Tripods", "Selfie Sticks"
    ]
    return render_template('admin/product_form.html', product=product, categories=categories, action="Edit")

@app.route('/product/delete/<int:id>')
@login_required
def delete_product(id):
    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()
    flash('Product deleted successfully!', 'success')
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    app.run(port=5001, debug=True)
