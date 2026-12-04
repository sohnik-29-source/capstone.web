
from flask import Flask, request, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import os
import jwt
import datetime

app = Flask(__name__, static_folder="static")

# SQLite database - no Supabase connection
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///home_harmony.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = os.getenv(
    "SECRET_KEY",
    "change-this-secret-key-before-deployment"
)

db = SQLAlchemy(app)
CORS(app)


# ---------------- USER TABLE ----------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


# ---------------- ITEMS TABLE ----------------

class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )
    kind = db.Column(db.String(30), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    category = db.Column(db.String(100), default="")
    amount = db.Column(db.Float, default=0)
    due_date = db.Column(db.String(20), default="")
    status = db.Column(db.String(30), default="Pending")
    notes = db.Column(db.Text, default="")
    created_at = db.Column(
        db.DateTime,
        default=datetime.datetime.utcnow
    )


# ---------------- JWT TOKEN ----------------

def token_for(user):
    return jwt.encode(
        {
            "uid": user.id,
            "exp": datetime.datetime.utcnow()
            + datetime.timedelta(days=7)
        },
        app.config["SECRET_KEY"],
        algorithm="HS256"
    )


# ---------------- AUTHENTICATION ----------------

def auth_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):

        header = request.headers.get("Authorization", "")

        try:
            token = header.replace("Bearer ", "")

            decoded = jwt.decode(
                token,
                app.config["SECRET_KEY"],
                algorithms=["HS256"]
            )

            request.user_id = decoded["uid"]

        except Exception:
            return jsonify({
                "error": "Please log in again."
            }), 401

        return fn(*args, **kwargs)

    return wrapper


# ---------------- SERIALIZE ITEM ----------------

def serialize(item):
    return {
        "id": item.id,
        "kind": item.kind,
        "title": item.title,
        "category": item.category,
        "amount": item.amount,
        "due_date": item.due_date,
        "status": item.status,
        "notes": item.notes
    }


# ---------------- HOME PAGE ----------------

@app.get("/")
def home():
    return send_from_directory("static", "index.html")


# ---------------- REGISTER ----------------

@app.post("/api/register")
def register():

    data = request.get_json() or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not name or not email or len(password) < 6:
        return jsonify({
            "error": "Enter your name, email and a password of at least 6 characters."
        }), 400

    if User.query.filter_by(email=email).first():
        return jsonify({
            "error": "An account with this email already exists."
        }), 409

    user = User(
        name=name,
        email=email,
        password=generate_password_hash(password)
    )

    db.session.add(user)
    db.session.commit()

    return jsonify({
        "token": token_for(user),
        "name": user.name
    })


# ---------------- LOGIN ----------------

@app.post("/api/login")
def login():

    data = request.get_json() or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    user = User.query.filter_by(email=email).first()

    if not user or not check_password_hash(
        user.password,
        password
    ):
        return jsonify({
            "error": "Incorrect email or password."
        }), 401

    return jsonify({
        "token": token_for(user),
        "name": user.name
    })


# ---------------- GET ALL ITEMS ----------------

@app.get("/api/items")
@auth_required
def get_items():

    rows = Item.query.filter_by(
        user_id=request.user_id
    ).order_by(
        Item.created_at.desc()
    ).all()

    return jsonify([
        serialize(item) for item in rows
    ])


# ---------------- ADD ITEM ----------------

@app.post("/api/items")
@auth_required
def add_item():

    data = request.get_json() or {}

    allowed = {
        "task",
        "grocery",
        "expense",
        "inventory",
        "room",
        "meal",
        "maintenance"
    }

    title = data.get("title", "").strip()

    if data.get("kind") not in allowed or not title:
        return jsonify({
            "error": "Choose a valid module and enter a title."
        }), 400

    try:
        amount = float(data.get("amount") or 0)
    except (TypeError, ValueError):
        return jsonify({
            "error": "Enter a valid amount."
        }), 400

    item = Item(
        user_id=request.user_id,
        kind=data["kind"],
        title=title,
        category=data.get("category", ""),
        amount=amount,
        due_date=data.get("due_date", ""),
        status=data.get("status", "Pending"),
        notes=data.get("notes", "")
    )

    db.session.add(item)
    db.session.commit()

    return jsonify(serialize(item)), 201


# ---------------- UPDATE ITEM ----------------

@app.patch("/api/items/<int:item_id>")
@auth_required
def update_item(item_id):

    item = Item.query.filter_by(
        id=item_id,
        user_id=request.user_id
    ).first_or_404()

    data = request.get_json() or {}

    for field in [
        "title",
        "category",
        "amount",
        "due_date",
        "status",
        "notes"
    ]:
        if field in data:
            setattr(item, field, data[field])

    db.session.commit()

    return jsonify(serialize(item))


# ---------------- DELETE ITEM ----------------

@app.delete("/api/items/<int:item_id>")
@auth_required
def delete_item(item_id):

    item = Item.query.filter_by(
        id=item_id,
        user_id=request.user_id
    ).first_or_404()

    db.session.delete(item)
    db.session.commit()

    return jsonify({
        "success": True
    })


# ---------------- USER PROFILE ----------------

@app.get("/api/profile")
@auth_required
def profile():

    user = db.session.get(User, request.user_id)

    if not user:
        return jsonify({
            "error": "User not found."
        }), 404

    return jsonify({
        "name": user.name,
        "email": user.email
    })


# ---------------- DATABASE INITIALIZATION ----------------

with app.app_context():
    db.create_all()


# ---------------- RUN APPLICATION ----------------

if __name__ == "__main__":
    app.run(
        debug=True,
        port=5000
    )
