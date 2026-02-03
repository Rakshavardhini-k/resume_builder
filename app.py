from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, render_template, request, redirect, session, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
import json


app = Flask(__name__)
app.secret_key = 'raksh_11'

# --- Database Configuration ---
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+mysqlconnector://root:raksh_11@localhost/resume_record_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)


# --- Admin Credentials ---
ADMIN_CREDENTIALS = {
    'username': 'admin',
    'password': 'admin1234'
}

# --- Resume Model ---
class Resume(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100))
    job_title = db.Column(db.String(100))
    email = db.Column(db.String(120))
    phone = db.Column(db.String(20))
    address = db.Column(db.String(200))
    summary = db.Column(db.Text)
    skills = db.Column(db.Text)
    experience = db.Column(db.Text)
    education = db.Column(db.Text)
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

# --- Resequence IDs ---
def resequence_ids():
    db.session.execute(text("SET FOREIGN_KEY_CHECKS = 0;"))
    db.session.execute(text("SET @new_id = 0;"))
    db.session.execute(text("UPDATE resume SET id = (@new_id := @new_id + 1) ORDER BY id;"))
    db.session.execute(text("ALTER TABLE resume AUTO_INCREMENT = 1;"))
    db.session.execute(text("SET FOREIGN_KEY_CHECKS = 1;"))
    db.session.commit()

# --- Routes ---
@app.route('/')
def index():
    if not session.get('user_id'):
        return redirect('/login')  # Redirect if user not logged in
    return render_template('index.html')
#--Builder Route --
@app.route('/builder')
def builder():
    return render_template('builder.html')
#-- Admin Route --
@app.route('/admin')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        return redirect('/admin-login')
    resumes = Resume.query.all()
    return render_template('admin.html', resumes=resumes)
#-- Admin Logn Route --
@app.route('/admin-login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username == ADMIN_CREDENTIALS['username'] and password == ADMIN_CREDENTIALS['password']:
            session['admin_logged_in'] = True
            return redirect('/admin')
        else:
            flash('Invalid credentials', 'danger')
            return redirect('/admin-login')
    return render_template('admin_login.html')
# -- admin logout --
@app.route('/admin-logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    return redirect('/admin-login')

@app.route('/submit', methods=['POST'])
def submit_resume():
    data = request.form
    new_resume = Resume(
        full_name=data.get('full_name'),
        job_title=data.get('job_title'),
        email=data.get('email'),
        phone=data.get('phone'),
        address=data.get('address'),
        summary=data.get('summary'),
        skills=data.get('skills'),
        experience=data.get('experience', '[]'),
        education=data.get('education', '[]')
    )
    db.session.add(new_resume)
    db.session.commit()
    return redirect('/')

@app.route('/delete/<int:resume_id>', methods=['POST'])
def delete_resume(resume_id):
    resume = Resume.query.get_or_404(resume_id)
    db.session.delete(resume)
    db.session.commit()
    resequence_ids()
    return redirect('/admin')

@app.route('/resume/<int:index>')
def view_resume(index):
    resume = Resume.query.order_by(Resume.id).offset(index - 1).first()
    if not resume:
        return "Resume not found", 404
    return render_template('resume_template.html',
                           resume=resume,
                           experience=json.loads(resume.experience or '[]'),
                           education=json.loads(resume.education or '[]'))

@app.route('/save-custom-resume', methods=['POST'])
def save_custom_resume():
    html = request.form.get('html')
    full_name = request.form.get('full_name')
    email = request.form.get('email')
    phone = request.form.get('phone')

    if not html or not full_name or not email or not phone:
        return "Missing data", 400

    resume = Resume(
        full_name=full_name,
        job_title="Custom Template",
        email=email,
        phone=phone,
        address=" ",
        summary=" ",
        skills="",
        experience="[]",
        education="[]"
    )
    db.session.add(resume)
    db.session.commit()

    flash("Custom resume saved successfully!", "success")
    return redirect('/')
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = generate_password_hash(request.form['password'])

        user = User(username=username, password=password)
        db.session.add(user)
        db.session.commit()
        flash("Registration successful. Please login.", "success")
        return redirect('/login')
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            flash("Login successful!", "success")
            return redirect('/')
        else:
            flash("Invalid credentials.", "danger")
            return redirect('/login')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('username', None)
    flash("Logged out successfully.", "info")
    return redirect('/')


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)


