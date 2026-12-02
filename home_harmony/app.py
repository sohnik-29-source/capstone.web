from flask import Flask, request, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import os, jwt, datetime

app = Flask(__name__, static_folder="static")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///home_harmony.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-secret-key")
db = SQLAlchemy(app)
CORS(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)

class Item(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    kind = db.Column(db.String(30), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    category = db.Column(db.String(100), default="")
    amount = db.Column(db.Float, default=0)
    due_date = db.Column(db.String(20), default="")
    status = db.Column(db.String(30), default="Pending")
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)

def token_for(user):
    return jwt.encode({"uid": user.id, "exp": datetime.datetime.utcnow() + datetime.timedelta(days=7)}, app.config["SECRET_KEY"], algorithm="HS256")

def auth_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        try:
            token = header.replace("Bearer ", "")
            uid = jwt.decode(token, app.config["SECRET_KEY"], algorithms=["HS256"])["uid"]
            request.user_id = uid
        except Exception:
            return jsonify({"error": "Please log in again."}), 401
        return fn(*args, **kwargs)
    return wrapper

@app.get("/")
def home():
    return send_from_directory("static", "index.html")

@app.post("/api/register")
def register():
    data = request.get_json() or {}
    name, email, password = data.get("name","").strip(), data.get("email","").strip().lower(), data.get("password","")
    if not name or not email or len(password) < 6:
        return jsonify({"error":"Enter your name, email and a password of at least 6 characters."}), 400
    if User.query.filter_by(email=email).first():
        return jsonify({"error":"An account with this email already exists."}), 409
    user = User(name=name, email=email, password=generate_password_hash(password))
    db.session.add(user); db.session.commit()
    return jsonify({"token":token_for(user), "name":user.name})

@app.post("/api/login")
def login():
    data = request.get_json() or {}
    user = User.query.filter_by(email=data.get("email","").strip().lower()).first()
    if not user or not check_password_hash(user.password, data.get("password","")):
        return jsonify({"error":"Incorrect email or password."}), 401
    return jsonify({"token":token_for(user), "name":user.name})

@app.get("/api/items")
@auth_required
def get_items():
    rows = Item.query.filter_by(user_id=request.user_id).order_by(Item.created_at.desc()).all()
    return jsonify([serialize(x) for x in rows])

def serialize(x):
    return {"id":x.id,"kind":x.kind,"title":x.title,"category":x.category,"amount":x.amount,
            "due_date":x.due_date,"status":x.status,"notes":x.notes}

@app.post("/api/items")
@auth_required
def add_item():
    d = request.get_json() or {}
    allowed = {"task","grocery","expense","inventory","room","meal","maintenance"}
    if d.get("kind") not in allowed or not d.get("title","").strip():
        return jsonify({"error":"Choose a valid module and enter a title."}), 400
    x = Item(user_id=request.user_id, kind=d["kind"], title=d["title"].strip(),
             category=d.get("category",""), amount=float(d.get("amount") or 0),
             due_date=d.get("due_date",""), status=d.get("status","Pending"), notes=d.get("notes",""))
    db.session.add(x); db.session.commit()
    return jsonify(serialize(x)), 201

@app.patch("/api/items/<int:item_id>")
@auth_required
def update_item(item_id):
    x = Item.query.filter_by(id=item_id, user_id=request.user_id).first_or_404()
    d = request.get_json() or {}
    for field in ["title","category","amount","due_date","status","notes"]:
        if field in d: setattr(x, field, d[field])
    db.session.commit()
    return jsonify(serialize(x))

@app.delete("/api/items/<int:item_id>")
@auth_required
def delete_item(item_id):
    x = Item.query.filter_by(id=item_id, user_id=request.user_id).first_or_404()
    db.session.delete(x); db.session.commit()
    return jsonify({"success":True})

@app.get("/api/profile")
@auth_required
def profile():
    u = User.query.get(request.user_id)
    return jsonify({"name":u.name,"email":u.email})

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
