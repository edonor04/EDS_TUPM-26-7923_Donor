import os, uuid
from pathlib import Path
from flask import Flask, render_template, redirect, url_for, flash, send_file, abort
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from models import db, User
from forms import RegisterForm, LoginForm, ProfileForm
from analysis.pipeline import run_pipeline, OUT, STATIC, ANIM, TABLES

ROOT = Path(__file__).resolve().parent
app = Flask(__name__, instance_relative_config=True)
os.makedirs(app.instance_path, exist_ok=True)
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'CHANGE-THIS-TO-A-LONG-RANDOM-SECRET')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(app.instance_path, 'app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(app.static_folder, 'uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024
NODE_FILTER = os.environ.get('AQU_NODE_FILTER', '').strip() or None

db.init_app(app)
CSRFProtect(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please sign in to access the research dashboard.'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            flash('That email address is already registered.', 'error')
        else:
            user = User(email=email, password=generate_password_hash(form.password.data), role='viewer')
            db.session.add(user); db.session.commit()
            flash('Account created. You can now sign in.', 'success')
            return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash('Signed in successfully.', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid email or password.', 'error')
    return render_template('login.html', form=form)

@app.route('/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    flash('You have signed out successfully.', 'success')
    return render_template('logout.html')

@app.route('/dashboard')
@login_required
def dashboard():
    summary = None; error = None
    try:
        summary = run_pipeline(NODE_FILTER)
    except (FileNotFoundError, ValueError, OSError, KeyError) as exc:
        error = str(exc)
    return render_template('dashboard.html', summary=summary, error=error)

@app.route('/analysis')
@login_required
def analysis_view():
    summary_path = TABLES / 'analysis_summary.json'
    if not summary_path.exists():
        flash('Run the analysis from the dashboard first.', 'error')
        return redirect(url_for('dashboard'))
    import json
    import pandas as pd
    summary = json.loads(summary_path.read_text(encoding='utf-8'))
    preview_path = TABLES / 'cleaned_data.csv'
    preview = pd.read_csv(preview_path).head(12).to_dict(orient='records') if preview_path.exists() else []
    return render_template('analysis.html', summary=summary, preview=preview)

@app.route('/research-output/<kind>/<filename>')
@login_required
def research_output(kind, filename):
    folders = {'static': STATIC, 'animations': ANIM, 'tables': TABLES}
    if kind not in folders or Path(filename).name != filename:
        abort(404)
    path = folders[kind] / filename
    if not path.is_file(): abort(404)
    return send_file(path)

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = ProfileForm()
    if form.validate_on_submit():
        current_user.display_name = form.display_name.data
        image = form.picture.data
        if image and image.filename:
            ext = image.filename.rsplit('.', 1)[-1].lower()
            if ext not in {'jpg','jpeg','png'}:
                flash('Use a JPG or PNG image.', 'error'); return redirect(url_for('profile'))
            filename = f'{current_user.id}_{uuid.uuid4().hex[:8]}_{secure_filename(image.filename)}'
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            current_user.image_filename = filename
        db.session.commit(); flash('Profile updated.', 'success')
        return redirect(url_for('dashboard'))
    if not form.display_name.data:
        form.display_name.data = current_user.display_name or current_user.email
    return render_template('profile.html', form=form)

@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

if __name__ == '__main__':
    with app.app_context(): db.create_all()
    app.run(debug=True)
