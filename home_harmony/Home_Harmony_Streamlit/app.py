
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from functools import wraps
from dotenv import load_dotenv
import requests
import os

load_dotenv()

app = Flask(__name__, static_folder="static")
CORS(app)

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

AUTH_URL = SUPABASE_URL + "/auth/v1"
REST_URL = SUPABASE_URL + "/rest/v1"


# SUPABASE HEADERS
def supabase_headers(token=None):

    headers = {
        "apikey": SUPABASE_KEY,
        "Content-Type": "application/json"
    }

    if token:
        headers["Authorization"] = "Bearer " + token

    return headers


# CHECK CONFIGURATION
def check_configuration():

    return bool(SUPABASE_URL and SUPABASE_KEY)


# AUTHENTICATION
def auth_required(fn):

    @wraps(fn)
    def wrapper(*args, **kwargs):

        if not check_configuration():
            return jsonify({
                "error": "Supabase configuration missing. Check your .env file."
            }), 500

        header = request.headers.get("Authorization", "")
        token = header.replace("Bearer ", "").strip()

        if not token:
            return jsonify({
                "error": "Please log in again."
            }), 401

        try:
            response = requests.get(
                AUTH_URL + "/user",
                headers=supabase_headers(token),
                timeout=20
            )

            if response.status_code != 200:
                return jsonify({
                    "error": "Your login session is invalid or expired. Please log in again."
                }), 401

            user = response.json()

            request.user_id = user["id"]
            request.current_user = user
            request.access_token = token

        except requests.RequestException:
            return jsonify({
                "error": "Authentication service unavailable."
            }), 503

        return fn(*args, **kwargs)

    return wrapper


# HOME PAGE
@app.get("/")
def home():

    return send_from_directory("static", "index.html")


# HEALTH CHECK
@app.get("/api/health")
def health():

    if not check_configuration():
        return jsonify({
            "status": "error",
            "message": "Supabase configuration missing."
        }), 500

    return jsonify({
        "status": "success",
        "message": "Home Harmony AI backend is running."
    })


# REGISTER
@app.post("/api/register")
def register():

    if not check_configuration():
        return jsonify({
            "error": "Supabase configuration missing."
        }), 500

    data = request.get_json() or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not name or not email or len(password) < 6:
        return jsonify({
            "error": "Enter your name, email and a password of at least 6 characters."
        }), 400

    try:

        response = requests.post(
            AUTH_URL + "/signup",
            headers=supabase_headers(),
            json={
                "email": email,
                "password": password,
                "data": {
                    "name": name
                }
            },
            timeout=20
        )

        try:
            result = response.json()
        except ValueError:
            result = {}

        if response.status_code not in (200, 201):
            return jsonify({
                "error": (
                    result.get("msg")
                    or result.get("message")
                    or result.get("error_description")
                    or result.get("error")
                    or response.text
                    or "Registration failed."
                )
            }), response.status_code

        session = result.get("session")

        if session and session.get("access_token"):

            return jsonify({
                "token": session["access_token"],
                "name": name,
                "email": email
            }), 201

        return jsonify({
            "message": "Account created. Please verify your email before logging in.",
            "name": name,
            "email": email
        }), 201

    except requests.RequestException:

        return jsonify({
            "error": "Supabase registration service unavailable."
        }), 503


# LOGIN
@app.post("/api/login")
def login():

    if not check_configuration():
        return jsonify({
            "error": "Supabase configuration missing."
        }), 500

    data = request.get_json() or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({
            "error": "Please enter your email and password."
        }), 400

    try:

        response = requests.post(
            AUTH_URL + "/token?grant_type=password",
            headers=supabase_headers(),
            json={
                "email": email,
                "password": password
            },
            timeout=20
        )

        try:
            result = response.json()
        except ValueError:
            result = {}

        if response.status_code != 200:

            error_message = (
                result.get("msg")
                or result.get("message")
                or result.get("error_description")
                or result.get("error")
                or "Login failed. Check your email and password."
            )

            return jsonify({
                "error": error_message
            }), response.status_code

        user = result.get("user", {})
        metadata = user.get("user_metadata") or {}

        return jsonify({
            "token": result["access_token"],
            "name": metadata.get("name", email.split("@")[0]),
            "email": email
        })

    except requests.RequestException:

        return jsonify({
            "error": "Login service unavailable."
        }), 503


# SERIALIZE ITEM
def serialize(item):

    return {
        "id": item.get("id"),
        "kind": item.get("kind"),
        "title": item.get("title"),
        "category": item.get("category"),
        "amount": item.get("amount"),
        "due_date": item.get("due_date"),
        "status": item.get("status"),
        "notes": item.get("notes")
    }


# GET ALL ITEMS
@app.get("/api/items")
@auth_required
def get_items():

    try:

        response = requests.get(
            REST_URL + "/items",
            headers=supabase_headers(request.access_token),
            params={
                "select": "*",
                "user_id": "eq." + request.user_id,
                "order": "created_at.desc"
            },
            timeout=20
        )

        if response.status_code != 200:
            return jsonify({
                "error": response.text
            }), response.status_code

        return jsonify([
            serialize(item) for item in response.json()
        ])

    except requests.RequestException:

        return jsonify({
            "error": "Unable to fetch records."
        }), 503


# ADD ITEM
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

    kind = data.get("kind")
    title = data.get("title", "").strip()

    if kind not in allowed or not title:
        return jsonify({
            "error": "Choose a valid module and enter a title."
        }), 400

    try:

        amount = float(data.get("amount") or 0)

        if amount < 0:
            return jsonify({
                "error": "Amount cannot be negative."
            }), 400

        item = {
            "user_id": request.user_id,
            "kind": kind,
            "title": title,
            "category": data.get("category", ""),
            "amount": amount,
            "due_date": data.get("due_date") or "",
            "status": data.get("status", "Pending"),
            "notes": data.get("notes", "")
        }

        response = requests.post(
            REST_URL + "/items",
            headers={
                **supabase_headers(request.access_token),
                "Prefer": "return=representation"
            },
            json=item,
            timeout=20
        )

        if response.status_code not in (200, 201):
            return jsonify({
                "error": response.text
            }), response.status_code

        rows = response.json()

        if not rows:
            return jsonify({
                "error": "Record was not saved."
            }), 500

        return jsonify(serialize(rows[0])), 201

    except (ValueError, TypeError):

        return jsonify({
            "error": "Enter a valid amount."
        }), 400

    except requests.RequestException:

        return jsonify({
            "error": "Unable to save record."
        }), 503


# UPDATE ITEM
@app.patch("/api/items/<int:item_id>")
@auth_required
def update_item(item_id):

    data = request.get_json() or {}

    allowed_fields = [
        "title",
        "category",
        "amount",
        "due_date",
        "status",
        "notes"
    ]

    update_data = {
        key: data[key]
        for key in allowed_fields
        if key in data
    }

    if "title" in update_data:
        update_data["title"] = str(update_data["title"]).strip()

        if not update_data["title"]:
            return jsonify({
                "error": "Title cannot be empty."
            }), 400

    if not update_data:
        return jsonify({
            "error": "No valid fields to update."
        }), 400

    try:

        response = requests.patch(
            REST_URL + "/items",
            headers={
                **supabase_headers(request.access_token),
                "Prefer": "return=representation"
            },
            params={
                "id": "eq." + str(item_id),
                "user_id": "eq." + request.user_id
            },
            json=update_data,
            timeout=20
        )

        if response.status_code not in (200, 204):
            return jsonify({
                "error": response.text
            }), response.status_code

        rows = response.json() if response.content else []

        if not rows:
            return jsonify({
                "error": "Record not found."
            }), 404

        return jsonify(serialize(rows[0]))

    except requests.RequestException:

        return jsonify({
            "error": "Unable to update record."
        }), 503


# DELETE ITEM
@app.delete("/api/items/<int:item_id>")
@auth_required
def delete_item(item_id):

    try:

        response = requests.delete(
            REST_URL + "/items",
            headers={
                **supabase_headers(request.access_token),
                "Prefer": "return=representation"
            },
            params={
                "id": "eq." + str(item_id),
                "user_id": "eq." + request.user_id
            },
            timeout=20
        )

        if response.status_code not in (200, 204):
            return jsonify({
                "error": response.text
            }), response.status_code

        return jsonify({
            "success": True
        })

    except requests.RequestException:

        return jsonify({
            "error": "Unable to delete record."
        }), 503


# PROFILE
@app.get("/api/profile")
@auth_required
def profile():

    user = request.current_user
    metadata = user.get("user_metadata") or {}

    return jsonify({
        "name": metadata.get("name", ""),
        "email": user.get("email", "")
    })


# RUN APPLICATION
if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
        use_reloader=False
    )
