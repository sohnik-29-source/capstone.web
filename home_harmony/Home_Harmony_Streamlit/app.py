
import streamlit as st
import sqlite3
import hashlib
import secrets
import json
from contextlib import contextmanager
from pathlib import Path
from datetime import date

st.set_page_config(
    page_title="Home Harmony AI",
    page_icon="🏡",
    layout="wide"
)

# =====================================
# SQLITE DATABASE
# =====================================

DB_PATH = Path(__file__).resolve().parent / "home_harmony.db"
NOTE_PREFIX = "__HOME_HARMONY_DATA__"

MODULES = {
    "Tasks": "task",
    "Groceries": "grocery",
    "Expenses": "expense",
    "Inventory": "inventory",
    "Room Organizer": "room",
    "Meal Planner": "meal",
    "Maintenance": "maintenance"
}


@contextmanager
def get_connection():
    connection = sqlite3.connect(DB_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                kind TEXT NOT NULL,
                title TEXT NOT NULL,
                category TEXT DEFAULT '',
                amount REAL DEFAULT 0,
                due_date TEXT DEFAULT '',
                status TEXT DEFAULT 'Pending',
                notes TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)


# =====================================
# PASSWORD SECURITY
# =====================================

def hash_password(password):
    salt = secrets.token_hex(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        260000
    ).hex()

    return salt + "$" + digest


def verify_password(password, stored_hash):
    try:
        salt, expected = stored_hash.split("$", 1)

        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            260000
        ).hex()

        return secrets.compare_digest(actual, expected)

    except (ValueError, AttributeError):
        return False


# =====================================
# LOCAL LOGIN AND REGISTRATION
# =====================================

def login_user(email, password):

    with get_connection() as connection:
        user = connection.execute(
            """
            SELECT id, name, email, password_hash
            FROM users
            WHERE email = ?
            """,
            (email.strip().lower(),)
        ).fetchone()

    if user is None or not verify_password(
        password,
        user["password_hash"]
    ):
        raise Exception("Incorrect email or password.")

    return {
        "access_token": secrets.token_urlsafe(32),
        "user": {
            "id": user["id"],
            "email": user["email"],
            "user_metadata": {
                "name": user["name"]
            }
        }
    }


def register_user(name, email, password):

    name = name.strip()
    email = email.strip().lower()

    if not name or not email or len(password) < 6:
        raise Exception(
            "Enter all details. Password must have at least 6 characters."
        )

    try:
        with get_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO users (name, email, password_hash)
                VALUES (?, ?, ?)
                """,
                (name, email, hash_password(password))
            )

            user_id = cursor.lastrowid

    except sqlite3.IntegrityError:
        raise Exception(
            "An account with this email already exists."
        )

    return {
        "session": {
            "access_token": secrets.token_urlsafe(32)
        },
        "user": {
            "id": user_id,
            "email": email
        }
    }


# =====================================
# DATABASE OPERATIONS
# =====================================

def get_items():

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT id, user_id, kind, title, category, amount,
                   due_date, status, notes, created_at
            FROM items
            WHERE user_id = ?
            ORDER BY created_at DESC, id DESC
            """,
            (int(st.session_state.user_id),)
        ).fetchall()

    return [dict(row) for row in rows]


def add_item(item):

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO items
                (user_id, kind, title, category, amount,
                 due_date, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(item["user_id"]),
                item["kind"],
                item["title"],
                item.get("category", ""),
                float(item.get("amount") or 0),
                str(item.get("due_date", "")),
                item.get("status", "Pending"),
                item.get("notes", "")
            )
        )


def update_item(item_id, data):

    allowed_fields = {
        "title",
        "category",
        "amount",
        "due_date",
        "status",
        "notes"
    }

    fields = [
        (key, value)
        for key, value in data.items()
        if key in allowed_fields
    ]

    if not fields:
        return

    assignments = ", ".join(
        f"{key} = ?" for key, value in fields
    )

    values = [value for key, value in fields]

    values.extend([
        int(item_id),
        int(st.session_state.user_id)
    ])

    with get_connection() as connection:
        cursor = connection.execute(
            f"""
            UPDATE items
            SET {assignments}
            WHERE id = ? AND user_id = ?
            """,
            values
        )

        if cursor.rowcount == 0:
            raise Exception(
                "Record not found or you do not have permission to update it."
            )


def delete_item(item_id):

    with get_connection() as connection:
        cursor = connection.execute(
            """
            DELETE FROM items
            WHERE id = ? AND user_id = ?
            """,
            (
                int(item_id),
                int(st.session_state.user_id)
            )
        )

        if cursor.rowcount == 0:
            raise Exception(
                "Record not found or you do not have permission to delete it."
            )


# =====================================
# THEME AND DESIGN
# =====================================

def apply_theme():

    st.markdown("""
    <style>

    html {
        scroll-behavior: smooth;
    }

    .stApp {
        background: linear-gradient(
            135deg,
            #FFF7F8,
            #F8F0FA,
            #FFF9F1
        );
        color: #493746;
    }

    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }

    h1, h2, h3, h4 {
        color: #925477 !important;
    }

    p, label, li {
        color: #493746 !important;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(
            180deg,
            #F8E5EF,
            #EEE6FA
        );
        border-right: 1px solid #E8C9DC;
    }

    [data-testid="stSidebar"] * {
        color: #70445F !important;
    }

    [data-testid="stTextInput"] label,
    [data-testid="stTextArea"] label,
    [data-testid="stSelectbox"] label,
    [data-testid="stNumberInput"] label,
    [data-testid="stDateInput"] label {
        color: #70445F !important;
        font-weight: 600 !important;
    }

    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea,
    [data-testid="stNumberInput"] input,
    [data-testid="stDateInput"] input {
        background: white !important;
        color: #493746 !important;
        border: 1px solid #DDB9CF !important;
        border-radius: 12px !important;
    }

    input::placeholder,
    textarea::placeholder {
        color: #907D8A !important;
        opacity: 1 !important;
    }

    [data-testid="stSelectbox"] div[data-baseweb="select"] {
        background: white !important;
        color: #493746 !important;
    }

    .stButton > button,
    .stFormSubmitButton > button {
        background: linear-gradient(
            90deg,
            #C46C98,
            #9872B5
        ) !important;
        color: white !important;
        border: none !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        padding: 0.65rem 1rem !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 5px 12px rgba(150,90,130,0.15);
    }

    .stButton > button:hover,
    .stFormSubmitButton > button:hover {
        transform: translateY(-3px) scale(1.02);
        box-shadow: 0 9px 20px rgba(150,90,130,0.25);
    }

    [data-testid="stMetric"] {
        background: rgba(255,255,255,0.9);
        border: 1px solid #EAD5E3;
        border-radius: 18px;
        padding: 16px;
        box-shadow: 0 8px 20px rgba(130,75,110,0.08);
        transition: all 0.3s ease;
    }

    [data-testid="stMetric"]:hover {
        transform: translateY(-6px);
        box-shadow: 0 14px 25px rgba(130,75,110,0.16);
    }

    [data-testid="stMetricValue"] {
        color: #A34F7D !important;
    }

    [data-testid="stVerticalBlockBorderWrapper"] {
        background: rgba(255,255,255,0.9) !important;
        border: 1px solid #EAD5E3 !important;
        border-radius: 20px !important;
        box-shadow: 0 8px 20px rgba(130,75,110,0.08);
        transition: all 0.3s ease !important;
    }

    [data-testid="stVerticalBlockBorderWrapper"]:hover {
        transform: perspective(1000px)
                   translateY(-5px)
                   rotateX(1deg);
        box-shadow: 0 16px 28px rgba(130,75,110,0.16);
    }

    [data-testid="stExpander"] {
        background: white;
        border: 1px solid #E5C9DA;
        border-radius: 14px;
    }

    .welcome-banner {
        background: linear-gradient(
            120deg,
            #FCE7EF,
            #EEE5FA,
            #FFF0E5
        );
        border-radius: 25px;
        padding: 30px;
        border: 1px solid #EAD5E3;
        box-shadow: 0 12px 30px rgba(150,90,130,0.12);
        animation: floatBanner 4s ease-in-out infinite;
    }

    @keyframes floatBanner {
        0%, 100% {
            transform: translateY(0);
        }

        50% {
            transform: translateY(-5px);
        }
    }

    .feature-carousel {
        display: flex;
        gap: 18px;
        overflow-x: auto;
        padding: 20px 8px 28px;
        scroll-snap-type: x mandatory;
        scroll-behavior: smooth;
    }

    .feature-carousel::-webkit-scrollbar {
        height: 7px;
    }

    .feature-carousel::-webkit-scrollbar-thumb {
        background: #D9A9C6;
        border-radius: 10px;
    }

    .feature-card {
        flex: 0 0 230px;
        min-height: 180px;
        padding: 25px 20px;
        border-radius: 22px;
        background: linear-gradient(
            145deg,
            white,
            #FCEAF2
        );
        border: 1px solid #EAD5E3;
        box-shadow: 0 8px 20px rgba(130,75,110,0.10);
        scroll-snap-align: start;
        transition: all 0.35s ease;
    }

    .feature-card:nth-child(even) {
        background: linear-gradient(
            145deg,
            white,
            #F0E8FA
        );
    }

    .feature-card:hover {
        transform: perspective(900px)
                   translateY(-10px)
                   rotateY(-5deg)
                   scale(1.03);
        box-shadow: 0 18px 30px rgba(130,75,110,0.18);
    }

    .feature-icon {
        font-size: 38px;
        margin-bottom: 12px;
    }

    .feature-title {
        color: #925477;
        font-size: 19px;
        font-weight: 700;
    }

    .feature-description {
        color: #60485A;
        font-size: 14px;
        line-height: 1.5;
    }

    hr {
        border-color: #E8D2E0;
    }

    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            animation-duration: 0.01ms !important;
            transition-duration: 0.01ms !important;
        }
    }

    </style>
    """, unsafe_allow_html=True)


# =====================================
# MODULE DETAILS STORAGE
# =====================================

def encode_details(details):
    return NOTE_PREFIX + json.dumps(details)


def decode_details(item):

    raw = item.get("notes") or ""

    if raw.startswith(NOTE_PREFIX):

        try:
            return json.loads(raw[len(NOTE_PREFIX):])

        except Exception:
            return {"notes": raw}

    return {"notes": raw}


# =====================================
# LOGIN PAGE
# =====================================

def show_login():

    st.markdown("""
    <div style="
        text-align:center;
        padding:35px 20px;
        background:linear-gradient(135deg,#FCE7EF,#EEE5FA);
        border-radius:24px;
        margin-bottom:25px;
        border:1px solid #EAD5E3;
        box-shadow:0 12px 30px rgba(150,90,130,0.12);
    ">
        <div style="font-size:58px;">🏡</div>

        <h1 style="color:#925477;font-size:40px;">
            Home Harmony AI
        </h1>

        <h3 style="color:#76549A;">
            Your Smart Home Organizer
        </h3>

        <p style="color:#60485A;">
            A beautiful space, a peaceful mind.
            Organize your home and simplify your everyday life.
        </p>
    </div>
    """, unsafe_allow_html=True)

    left, center, right = st.columns([1, 2, 1])

    with center:

        with st.container(border=True):

            login_tab, register_tab = st.tabs(
                ["♡ Login", "✿ Create Account"]
            )

            with login_tab:

                st.subheader("Welcome Back! ♡")

                with st.form("login_form"):

                    email = st.text_input("Email Address")

                    password = st.text_input(
                        "Password",
                        type="password"
                    )

                    submitted = st.form_submit_button(
                        "Login",
                        use_container_width=True
                    )

                    if submitted:

                        try:

                            if not email or not password:
                                st.warning(
                                    "Enter your email and password."
                                )

                            else:

                                result = login_user(email, password)
                                user = result.get("user", {})

                                st.session_state.token = result["access_token"]
                                st.session_state.user_id = user["id"]

                                st.session_state.name = (
                                    user.get("user_metadata", {}).get("name")
                                    or email.split("@")[0]
                                )

                                st.rerun()

                        except Exception as error:
                            st.error(str(error))

            with register_tab:

                st.subheader("Create Your Account ✿")

                with st.form("register_form"):

                    name = st.text_input("Full Name")

                    email = st.text_input(
                        "Email Address",
                        key="register_email"
                    )

                    password = st.text_input(
                        "Create Password",
                        type="password",
                        key="register_password"
                    )

                    submitted = st.form_submit_button(
                        "Create Account",
                        use_container_width=True
                    )

                    if submitted:

                        try:

                            if not name or not email or len(password) < 6:
                                st.warning(
                                    "Enter all details. Password must have at least 6 characters."
                                )

                            else:

                                result = register_user(
                                    name,
                                    email,
                                    password
                                )

                                user = result.get("user", {})

                                st.session_state.token = (
                                    result["session"]["access_token"]
                                )

                                st.session_state.user_id = user["id"]
                                st.session_state.name = name

                                st.rerun()

                        except Exception as error:
                            st.error(str(error))


# =====================================
# DASHBOARD
# =====================================

def show_dashboard(items):

    st.markdown("""
    <div class="welcome-banner">
        <div style="font-size:48px;">🏡 ✨</div>

        <h1 style="color:#925477;">
            Welcome to Your Home ♡
        </h1>

        <p style="color:#60485A;font-size:17px;">
            A little organization makes every day more beautiful.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.write("")

    st.subheader(
        "Hello, " + st.session_state.name + "! 💗"
    )

    total = len(items)

    tasks = sum(
        1 for x in items
        if x["kind"] == "task"
    )

    groceries = sum(
        1 for x in items
        if x["kind"] == "grocery"
    )

    expenses = sum(
        float(x.get("amount") or 0)
        for x in items
        if x["kind"] == "expense"
    )

    a, b, c, d = st.columns(4)

    a.metric("♡ Total Records", total)
    b.metric("✿ Tasks", tasks)
    c.metric("🛒 Groceries", groceries)
    d.metric("₹ Expenses", f"{expenses:.2f}")

    st.divider()

    st.subheader("Explore Your Home ✨")

    st.caption(
        "Scroll horizontally to explore your features →"
    )

    st.markdown("""
    <div class="feature-carousel">

        <div class="feature-card">
            <div class="feature-icon">📝</div>
            <div class="feature-title">Daily Tasks</div>
            <div class="feature-description">
                Organize daily responsibilities.
            </div>
        </div>

        <div class="feature-card">
            <div class="feature-icon">🛒</div>
            <div class="feature-title">Groceries</div>
            <div class="feature-description">
                Manage shopping lists and essentials.
            </div>
        </div>

        <div class="feature-card">
            <div class="feature-icon">💗</div>
            <div class="feature-title">Expenses</div>
            <div class="feature-description">
                Track household spending.
            </div>
        </div>

        <div class="feature-card">
            <div class="feature-icon">📦</div>
            <div class="feature-title">Inventory</div>
            <div class="feature-description">
                Manage household products.
            </div>
        </div>

        <div class="feature-card">
            <div class="feature-icon">🛋️</div>
            <div class="feature-title">Room Organizer</div>
            <div class="feature-description">
                Organize beautiful spaces.
            </div>
        </div>

        <div class="feature-card">
            <div class="feature-icon">🍓</div>
            <div class="feature-title">Meal Planner</div>
            <div class="feature-description">
                Plan everyday meals.
            </div>
        </div>

        <div class="feature-card">
            <div class="feature-icon">🪴</div>
            <div class="feature-title">Maintenance</div>
            <div class="feature-description">
                Maintain your home.
            </div>
        </div>

    </div>
    """, unsafe_allow_html=True)

    st.info(
        "A peaceful home starts with small, organized steps. ♡"
    )


# =====================================
# SAVE RECORD FUNCTION
# =====================================

def save_record(
    kind,
    title,
    category,
    amount,
    record_date,
    status,
    details
):

    if not title or not title.strip():
        st.warning("Please enter a name or title.")
        return

    try:

        record = {
            "user_id": st.session_state.user_id,
            "kind": kind,
            "title": title.strip(),
            "category": category,
            "amount": amount,
            "due_date": str(record_date),
            "status": status,
            "notes": encode_details(details)
        }

        add_item(record)

        st.success(
            "Your record has been saved successfully! ♡"
        )

        st.rerun()

    except Exception as error:
        st.error("Unable to save record: " + str(error))


# =====================================
# MODULE-SPECIFIC FORMS
# =====================================

def show_module(module_name, kind, items):

    module_info = {
        "Tasks": {
            "icon": "📝",
            "description": "Plan your daily responsibilities."
        },
        "Groceries": {
            "icon": "🛒",
            "description": "Manage your shopping list."
        },
        "Expenses": {
            "icon": "💰",
            "description": "Track your household spending."
        },
        "Inventory": {
            "icon": "📦",
            "description": "Keep track of household products."
        },
        "Room Organizer": {
            "icon": "🛋️",
            "description": "Organize your rooms and furniture."
        },
        "Meal Planner": {
            "icon": "🍓",
            "description": "Plan your meals and ingredients."
        },
        "Maintenance": {
            "icon": "🪴",
            "description": "Schedule home maintenance activities."
        }
    }

    info = module_info[module_name]

    st.markdown(
        f"""
        <div class="welcome-banner">
            <h1 style="color:#925477;">
                {info["icon"]} {module_name}
            </h1>
            <p style="color:#60485A;">
                {info["description"]}
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.write("")

    # ---------------------------------
    # TASKS
    # ---------------------------------

    if kind == "task":

        with st.container(border=True):

            st.subheader("➕ Add a New Task")

            with st.form("task_form"):

                title = st.text_input("Task Title")

                category = st.selectbox(
                    "Task Category",
                    [
                        "Cleaning",
                        "Cooking",
                        "Shopping",
                        "Personal",
                        "Other"
                    ]
                )

                due_date = st.date_input(
                    "Due Date",
                    value=date.today()
                )

                priority = st.selectbox(
                    "Priority",
                    ["High", "Medium", "Low"]
                )

                status = st.selectbox(
                    "Task Status",
                    ["Pending", "In Progress", "Completed"]
                )

                description = st.text_area("Description")

                submitted = st.form_submit_button(
                    "♡ Save Task",
                    use_container_width=True
                )

                if submitted:

                    save_record(
                        kind,
                        title,
                        category,
                        0,
                        due_date,
                        status,
                        {
                            "priority": priority,
                            "description": description
                        }
                    )

    # ---------------------------------
    # GROCERIES
    # ---------------------------------

    elif kind == "grocery":

        with st.container(border=True):

            st.subheader("➕ Add Grocery Item")

            with st.form("grocery_form"):

                title = st.text_input("Item Name")

                category = st.selectbox(
                    "Grocery Category",
                    [
                        "Vegetables",
                        "Fruits",
                        "Dairy",
                        "Bakery",
                        "Snacks",
                        "Beverages",
                        "Household",
                        "Other"
                    ]
                )

                col1, col2 = st.columns(2)

                with col1:
                    quantity = st.number_input(
                        "Quantity",
                        min_value=0.1,
                        value=1.0
                    )

                with col2:
                    unit = st.selectbox(
                        "Unit",
                        [
                            "Pieces",
                            "Kg",
                            "Grams",
                            "Litres",
                            "Packets",
                            "Bottles",
                            "Other"
                        ]
                    )

                price = st.number_input(
                    "Estimated Price (₹)",
                    min_value=0.0,
                    value=0.0
                )

                status = st.selectbox(
                    "Shopping Status",
                    ["To Buy", "Purchased"]
                )

                notes = st.text_area("Notes")

                submitted = st.form_submit_button(
                    "♡ Save Grocery",
                    use_container_width=True
                )

                if submitted:

                    save_record(
                        kind,
                        title,
                        category,
                        price,
                        date.today(),
                        status,
                        {
                            "quantity": quantity,
                            "unit": unit,
                            "notes": notes
                        }
                    )

    # ---------------------------------
    # EXPENSES
    # ---------------------------------

    elif kind == "expense":

        with st.container(border=True):

            st.subheader("➕ Add New Expense")

            with st.form("expense_form"):

                title = st.text_input("Expense Name")

                category = st.selectbox(
                    "Expense Category",
                    [
                        "Food",
                        "Rent",
                        "Electricity",
                        "Water",
                        "Shopping",
                        "Transport",
                        "Internet",
                        "Maintenance",
                        "Other"
                    ]
                )

                amount = st.number_input(
                    "Amount (₹)",
                    min_value=0.0,
                    value=0.0,
                    step=10.0
                )

                payment_method = st.selectbox(
                    "Payment Method",
                    [
                        "Cash",
                        "UPI",
                        "Credit Card",
                        "Debit Card",
                        "Bank Transfer",
                        "Other"
                    ]
                )

                expense_date = st.date_input(
                    "Expense Date",
                    value=date.today()
                )

                notes = st.text_area("Notes")

                submitted = st.form_submit_button(
                    "♡ Save Expense",
                    use_container_width=True
                )

                if submitted:

                    save_record(
                        kind,
                        title,
                        category,
                        amount,
                        expense_date,
                        "Recorded",
                        {
                            "payment_method": payment_method,
                            "notes": notes
                        }
                    )

    # ---------------------------------
    # INVENTORY
    # ---------------------------------

    elif kind == "inventory":

        with st.container(border=True):

            st.subheader("➕ Add Inventory Item")

            with st.form("inventory_form"):

                title = st.text_input("Item Name")

                category = st.selectbox(
                    "Item Category",
                    [
                        "Kitchen",
                        "Bedroom",
                        "Bathroom",
                        "Cleaning",
                        "Electronics",
                        "Furniture",
                        "Other"
                    ]
                )

                quantity = st.number_input(
                    "Quantity",
                    min_value=0.0,
                    value=1.0
                )

                location = st.text_input(
                    "Storage Location",
                    placeholder="Example: Kitchen shelf"
                )

                purchase_date = st.date_input(
                    "Purchase Date",
                    value=date.today()
                )

                expiry_date = st.date_input(
                    "Expiry Date",
                    value=date.today(),
                    help="For items without an expiry date, you can leave today's date."
                )

                notes = st.text_area("Notes")

                submitted = st.form_submit_button(
                    "♡ Save Inventory",
                    use_container_width=True
                )

                if submitted:

                    save_record(
                        kind,
                        title,
                        category,
                        0,
                        purchase_date,
                        "Available",
                        {
                            "quantity": quantity,
                            "location": location,
                            "expiry_date": str(expiry_date),
                            "notes": notes
                        }
                    )

    # ---------------------------------
    # ROOM ORGANIZER
    # ---------------------------------

    elif kind == "room":

        with st.container(border=True):

            st.subheader("➕ Organize a Room")

            with st.form("room_form"):

                title = st.text_input(
                    "Room / Item Name",
                    placeholder="Example: Bedroom wardrobe"
                )

                room_type = st.selectbox(
                    "Room Type",
                    [
                        "Living Room",
                        "Bedroom",
                        "Kitchen",
                        "Bathroom",
                        "Study Room",
                        "Balcony",
                        "Other"
                    ]
                )

                furniture = st.text_input(
                    "Furniture / Items",
                    placeholder="Example: Wardrobe, table, shelves"
                )

                status = st.selectbox(
                    "Organization Status",
                    [
                        "Not Started",
                        "In Progress",
                        "Organized"
                    ]
                )

                notes = st.text_area("Organization Notes")

                submitted = st.form_submit_button(
                    "♡ Save Room Details",
                    use_container_width=True
                )

                if submitted:

                    save_record(
                        kind,
                        title,
                        room_type,
                        0,
                        date.today(),
                        status,
                        {
                            "furniture": furniture,
                            "notes": notes
                        }
                    )

    # ---------------------------------
    # MEAL PLANNER
    # ---------------------------------

    elif kind == "meal":

        with st.container(border=True):

            st.subheader("➕ Plan a Meal")

            with st.form("meal_form"):

                title = st.text_input("Meal Name")

                meal_type = st.selectbox(
                    "Meal Type",
                    [
                        "Breakfast",
                        "Lunch",
                        "Dinner",
                        "Snacks"
                    ]
                )

                meal_date = st.date_input(
                    "Meal Date",
                    value=date.today()
                )

                ingredients = st.text_area(
                    "Ingredients",
                    placeholder="Example: Rice, vegetables, spices"
                )

                preparation = st.text_area(
                    "Preparation Notes"
                )

                status = st.selectbox(
                    "Meal Status",
                    [
                        "Planned",
                        "Preparing",
                        "Completed"
                    ]
                )

                submitted = st.form_submit_button(
                    "♡ Save Meal Plan",
                    use_container_width=True
                )

                if submitted:

                    save_record(
                        kind,
                        title,
                        meal_type,
                        0,
                        meal_date,
                        status,
                        {
                            "ingredients": ingredients,
                            "preparation": preparation
                        }
                    )

    # ---------------------------------
    # MAINTENANCE
    # ---------------------------------

    elif kind == "maintenance":

        with st.container(border=True):

            st.subheader("➕ Add Maintenance Task")

            with st.form("maintenance_form"):

                title = st.text_input("Maintenance Task")

                category = st.selectbox(
                    "Maintenance Category",
                    [
                        "Plumbing",
                        "Electrical",
                        "Cleaning",
                        "Appliance Repair",
                        "Painting",
                        "Gardening",
                        "Other"
                    ]
                )

                scheduled_date = st.date_input(
                    "Scheduled Date",
                    value=date.today()
                )

                priority = st.selectbox(
                    "Priority",
                    ["High", "Medium", "Low"]
                )

                status = st.selectbox(
                    "Maintenance Status",
                    [
                        "Pending",
                        "Scheduled",
                        "Completed"
                    ]
                )

                notes = st.text_area("Notes")

                submitted = st.form_submit_button(
                    "♡ Save Maintenance",
                    use_container_width=True
                )

                if submitted:

                    save_record(
                        kind,
                        title,
                        category,
                        0,
                        scheduled_date,
                        status,
                        {
                            "priority": priority,
                            "notes": notes
                        }
                    )

    # =================================
    # DISPLAY SAVED RECORDS
    # =================================

    st.divider()
    st.subheader("Your Saved Records ♡")

    module_items = [
        x for x in items
        if x["kind"] == kind
    ]

    if not module_items:

        st.info(
            "No records added yet. Add your first record above!"
        )

        return

    for item in module_items:

        details = decode_details(item)

        with st.container(border=True):

            st.markdown(
                "### " + str(item.get("title") or "Untitled")
            )

            if kind == "task":

                st.write("Category:", item.get("category"))
                st.write("Due Date:", item.get("due_date"))
                st.write(
                    "Priority:",
                    details.get("priority", "Not specified")
                )
                st.write(
                    "Description:",
                    details.get("description", "")
                )

            elif kind == "grocery":

                st.write("Category:", item.get("category"))
                st.write(
                    "Quantity:",
                    str(details.get("quantity", "")),
                    details.get("unit", "")
                )
                st.write(
                    "Estimated Price: ₹",
                    item.get("amount") or 0
                )
                st.write("Notes:", details.get("notes", ""))

            elif kind == "expense":

                st.write("Category:", item.get("category"))
                st.write(
                    "Amount: ₹",
                    item.get("amount") or 0
                )
                st.write(
                    "Payment Method:",
                    details.get("payment_method", "Not specified")
                )
                st.write("Expense Date:", item.get("due_date"))
                st.write("Notes:", details.get("notes", ""))

            elif kind == "inventory":

                st.write("Category:", item.get("category"))
                st.write("Quantity:", details.get("quantity", ""))
                st.write(
                    "Storage Location:",
                    details.get("location", "")
                )
                st.write("Purchase Date:", item.get("due_date"))
                st.write(
                    "Expiry Date:",
                    details.get("expiry_date", "")
                )
                st.write("Notes:", details.get("notes", ""))

            elif kind == "room":

                st.write("Room Type:", item.get("category"))
                st.write(
                    "Furniture / Items:",
                    details.get("furniture", "")
                )
                st.write("Notes:", details.get("notes", ""))

            elif kind == "meal":

                st.write("Meal Type:", item.get("category"))
                st.write("Meal Date:", item.get("due_date"))
                st.write(
                    "Ingredients:",
                    details.get("ingredients", "")
                )
                st.write(
                    "Preparation:",
                    details.get("preparation", "")
                )

            elif kind == "maintenance":

                st.write("Category:", item.get("category"))
                st.write(
                    "Scheduled Date:",
                    item.get("due_date")
                )
                st.write(
                    "Priority:",
                    details.get("priority", "")
                )
                st.write("Notes:", details.get("notes", ""))

            st.write(
                "Status:",
                item.get("status", "Not specified")
            )

            status_options = {
                "task": [
                    "Pending",
                    "In Progress",
                    "Completed"
                ],
                "grocery": [
                    "To Buy",
                    "Purchased"
                ],
                "expense": [
                    "Recorded"
                ],
                "inventory": [
                    "Available",
                    "Low Stock",
                    "Out of Stock"
                ],
                "room": [
                    "Not Started",
                    "In Progress",
                    "Organized"
                ],
                "meal": [
                    "Planned",
                    "Preparing",
                    "Completed"
                ],
                "maintenance": [
                    "Pending",
                    "Scheduled",
                    "Completed"
                ]
            }

            choices = status_options[kind]
            current_status = item.get("status") or choices[0]

            selected_status = st.selectbox(
                "Update Status",
                choices,
                index=(
                    choices.index(current_status)
                    if current_status in choices
                    else 0
                ),
                key="status_" + str(item["id"])
            )

            col1, col2 = st.columns(2)

            with col1:

                if st.button(
                    "Update Status",
                    key="update_" + str(item["id"])
                ):

                    try:

                        update_item(
                            item["id"],
                            {"status": selected_status}
                        )

                        st.success("Status updated!")
                        st.rerun()

                    except Exception as error:
                        st.error(str(error))

            with col2:

                if st.button(
                    "Delete Record",
                    key="delete_" + str(item["id"])
                ):

                    try:

                        delete_item(item["id"])

                        st.success("Record deleted!")
                        st.rerun()

                    except Exception as error:
                        st.error(str(error))


# =====================================
# MAIN APPLICATION
# =====================================

def main():

    apply_theme()

    if "token" not in st.session_state:
        st.session_state.token = None

    if "user_id" not in st.session_state:
        st.session_state.user_id = None

    if "name" not in st.session_state:
        st.session_state.name = ""

    if not st.session_state.token:

        show_login()
        return

    with st.sidebar:

        st.markdown("""
        <div style="text-align:center;padding:15px 5px;">
            <div style="font-size:45px;">🏡</div>
            <h2 style="color:#925477;">Home Harmony AI</h2>
            <p style="color:#70445F;">Your happy home space ♡</p>
        </div>
        """, unsafe_allow_html=True)

        st.divider()

        st.write(
            "Welcome, " + st.session_state.name + "!"
        )

        page = st.radio(
            "Explore Your Home",
            [
                "Dashboard",
                "Tasks",
                "Groceries",
                "Expenses",
                "Inventory",
                "Room Organizer",
                "Meal Planner",
                "Maintenance"
            ]
        )

        st.divider()

        if st.button(
            "Logout",
            use_container_width=True
        ):

            st.session_state.token = None
            st.session_state.user_id = None
            st.session_state.name = ""

            st.rerun()

    try:

        items = get_items()

        if page == "Dashboard":

            show_dashboard(items)

        else:

            show_module(
                page,
                MODULES[page],
                items
            )

    except Exception as error:

        st.error(
            "Unable to load your records: " + str(error)
        )


# =====================================
# START APPLICATION
# =====================================

initialize_database()
main()
