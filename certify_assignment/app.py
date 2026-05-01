from flask import Flask, request, jsonify, session
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import uuid

from models import db, Admin, Opportunity
import config

app = Flask(__name__)
app.config.from_object(config)
app.config['SESSION_COOKIE_SAMESITE'] = 'None'
app.config['SESSION_COOKIE_SECURE'] = False  # True only for HTTPS
db.init_app(app)
CORS(app, supports_credentials=True, origins=[
    "http://127.0.0.1:5500",
    "http://localhost:5500"
])

with app.app_context():
    db.create_all()

# ================= SIGNUP =================
@app.route('/api/signup', methods=['POST'])
def signup():
    data = request.get_json()

    if not all([data.get('name'), data.get('email'), data.get('password'), data.get('confirm')]):
        return jsonify({"error": "All fields required"}), 400

    if data['password'] != data['confirm']:
        return jsonify({"error": "Passwords do not match"}), 400

    if len(data['password']) < 8:
        return jsonify({"error": "Password must be at least 8 chars"}), 400

    if Admin.query.filter_by(email=data['email']).first():
        return jsonify({"error": "Account already exists"}), 400

    admin = Admin(
        full_name=data['name'],
        email=data['email'],
        password=generate_password_hash(data['password'])
    )

    db.session.add(admin)
    db.session.commit()

    return jsonify({"message": "Signup successful"})


# ================= LOGIN =================
@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()

    admin = Admin.query.filter_by(email=data.get('email')).first()

    if not admin or not check_password_hash(admin.password, data.get('password')):
        return jsonify({"error": "Invalid email or password"}), 401

    session['admin_id'] = admin.id

    if data.get('remember'):
        session.permanent = True
        app.permanent_session_lifetime = timedelta(days=7)

    return jsonify({"message": "Login successful"})


# ================= LOGOUT =================
@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})


# ================= FORGOT PASSWORD =================
reset_tokens = {}

@app.route('/api/forgot-password', methods=['POST'])
def forgot_password():
    data = request.get_json()
    email = data.get('email')

    admin = Admin.query.filter_by(email=email).first()

    if admin:
        token = str(uuid.uuid4())
        reset_tokens[token] = {
            "email": email,
            "expires": datetime.utcnow() + timedelta(hours=1)
        }
        print(f"RESET LINK: http://localhost:5000/reset/{token}")

    return jsonify({"message": "If email exists, reset link sent"})


# ================= OPPORTUNITIES =================

def current_admin():
    return session.get('admin_id')


@app.route('/api/opportunities', methods=['GET'])
def get_opportunities():
    admin_id = current_admin()
    if not admin_id:
        return jsonify({"error": "Unauthorized"}), 401

    opps = Opportunity.query.filter_by(admin_id=admin_id).all()

    return jsonify([{
        "id": o.id,
        "name": o.name,
        "duration": o.duration,
        "start_date": o.start_date,
        "description": o.description,
        "skills": o.skills,
        "category": o.category,
        "future": o.future,
        "max_applicants": o.max_applicants
    } for o in opps])


@app.route('/api/opportunities', methods=['POST'])
def create_opportunity():
    admin_id = current_admin()
    if not admin_id:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json()

    opp = Opportunity(
        name=data['name'],
        duration=data['duration'],
        start_date=data['start_date'],
        description=data['description'],
        skills=data['skills'],
        category=data['category'],
        future=data['future'],
        max_applicants=data.get('max_applicants'),
        admin_id=admin_id
    )

    db.session.add(opp)
    db.session.commit()

    return jsonify({"message": "Created"})


@app.route('/api/opportunities/<int:id>', methods=['DELETE'])
def delete_opportunity(id):
    admin_id = current_admin()
    opp = Opportunity.query.get(id)

    if not opp or opp.admin_id != admin_id:
        return jsonify({"error": "Unauthorized"}), 403

    db.session.delete(opp)
    db.session.commit()

    return jsonify({"message": "Deleted"})

@app.route("/")
def home():
    return "Backend is running successfully 🚀"


if __name__ == '__main__':
    app.run(debug=True)
    