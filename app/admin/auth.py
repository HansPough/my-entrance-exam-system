from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.models import Admin
from app.utils.validators import is_valid_email

# 2.1 Admin Login - handles logging in and logging out.
auth_bp = Blueprint('admin_auth', __name__)


@auth_bp.route('/')
def index():
    """Trigger: 'Admin opens the admin panel.' Logged in -> dashboard, otherwise
    @login_required on the dashboard sends them to the login page."""
    return redirect(url_for('admin.dashboard'))


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    # Already signed in - no need to show the form again
    if current_user.is_authenticated:
        return redirect(url_for('admin.dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        admin = Admin.query.filter_by(username=username).first() if username and password else None

        # Same message for a wrong username or a wrong password,
        # so the page never reveals which usernames exist.
        if admin and check_password_hash(admin.password_hash, password):
            login_user(admin)
            return redirect(url_for('admin.dashboard'))

        flash('Invalid username or password.')

    return render_template('admin/login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('admin_auth.login'))


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for('admin.dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        new = request.form.get('new_password', '')
        confirm = request.form.get('confirm_password', '')

        admin = Admin.query.filter_by(email=email).first() if email else None
        if admin is None:
            flash('No admin account uses that email address.')
        elif len(new) < 8:
            flash('Your new password must be at least 8 characters long.')
        elif new != confirm:
            flash('The new passwords do not match.')
        else:
            admin.password_hash = generate_password_hash(new)
            db.session.commit()
            flash('Password reset. You can log in now.', 'success')
            return redirect(url_for('admin_auth.login'))

    return render_template('admin/forgot_password.html')


@auth_bp.route('/account/credentials', methods=['POST'])
@login_required
def update_credentials():
    full_name = request.form.get('full_name', '').strip() or None
    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip().lower()

    if not username:
        flash('Username cannot be empty.', 'error')
    elif (Admin.query
          .filter(Admin.username == username, Admin.id != current_user.id)
          .first()):
        flash('That username is already taken.', 'error')
    elif not is_valid_email(email):
        flash('Please enter a valid email address.', 'error')
    elif (Admin.query
          .filter(Admin.email == email, Admin.id != current_user.id)
          .first()):
        flash('That email address is already in use.', 'error')
    else:
        current_user.full_name = full_name
        current_user.username = username
        current_user.email = email
        db.session.commit()
        flash('Credentials updated.', 'success')

    return redirect(url_for('admin.dashboard'))


@auth_bp.route('/account/password', methods=['POST'])
@login_required
def change_password():
    current = request.form.get('current_password', '')
    new = request.form.get('new_password', '')
    confirm = request.form.get('confirm_password', '')

    if not check_password_hash(current_user.password_hash, current):
        flash('Your current password is incorrect.', 'error')
    elif len(new) < 8:
        flash('Your new password must be at least 8 characters long.', 'error')
    elif new != confirm:
        flash('The new passwords do not match.', 'error')
    elif new == current:
        flash('Choose a password different from the current one.', 'error')
    else:
        current_user.password_hash = generate_password_hash(new)
        db.session.commit()
        flash('Password changed.', 'success')

    return redirect(url_for('admin.dashboard'))