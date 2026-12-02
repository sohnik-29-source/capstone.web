
import streamlit as st
import requests
import os
from datetime import date

st.set_page_config(
    page_title="Home Harmony AI",
    page_icon="🏡",
    layout="wide"
)

# =====================================
# SUPABASE CONFIGURATION
# =====================================

try:
    SUPABASE_URL = st.secrets["SUPABASE_URL"].rstrip("/")
    SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
except Exception:
    SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

AUTH_URL = SUPABASE_URL + "/auth/v1"
REST_URL = SUPABASE_URL + "/rest/v1"

MODULES = {
    "Tasks": "task",
    "Groceries": "grocery",
    "Expenses": "expense",
    "Inventory": "inventory",
    "Room Organizer": "room",
    "Meal Planner": "meal",
    "Maintenance": "maintenance"
}


# =====================================
# PREMIUM PINK LAVENDER THEME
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
            #FFF7F8 0%,
            #F8F0FA 50%,
            #FFF9F1 100%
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
        font-weight: 700 !important;
    }

    p, label, li {
        color: #493746 !important;
    }

    /* SIDEBAR */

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

    /* INPUT LABELS */

    [data-testid="stTextInput"] label,
    [data-testid="stTextArea"] label,
    [data-testid="stSelectbox"] label,
    [data-testid="stNumberInput"] label,
    [data-testid="stDateInput"] label {
        color: #70445F !important;
        font-weight: 600 !important;
    }

    /* INPUT BOXES */

    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea,
    [data-testid="stNumberInput"] input,
    [data-testid="stDateInput"] input {
        background-color: #FFFFFF !important;
        color: #493746 !important;
        border: 1px solid #DDB9CF !important;
        border-radius: 12px !important;
    }

    input::placeholder,
    textarea::placeholder {
        color: #907D8A !important;
        opacity: 1 !important;
    }

    /* SELECT BOX */

    [data-testid="stSelectbox"] div[data-baseweb="select"] {
        background-color: #FFFFFF !important;
        color: #493746 !important;
    }

    /* BUTTONS */

    .stButton > button,
    .stFormSubmitButton > button {
        background: linear-gradient(
            90deg,
            #C46C98,
            #9872B5
        ) !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        padding: 0.65rem 1rem !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 5px 12px rgba(150, 90, 130, 0.15);
    }

    .stButton > button *,
    .stFormSubmitButton > button * {
        color: #FFFFFF !important;
    }

    .stButton > button:hover,
    .stFormSubmitButton > button:hover {
        background: linear-gradient(
            90deg,
            #AD527F,
            #80569F
        ) !important;
        transform: translateY(-3px) scale(1.02);
        box-shadow: 0 9px 20px rgba(150, 90, 130, 0.25);
    }

    /* TABS */

    [data-testid="stTabs"] button {
        color: #925477 !important;
        font-weight: 700 !important;
    }

    [data-testid="stTabs"] button p {
        color: #925477 !important;
    }

    /* METRICS */

    [data-testid="stMetric"] {
        background: rgba(255,255,255,0.9);
        border: 1px solid #EAD5E3;
        border-radius: 18px;
        padding: 16px;
        box-shadow: 0 8px 20px rgba(130, 75, 110, 0.08);
        transition: all 0.3s ease;
    }

    [data-testid="stMetric"]:hover {
        transform: translateY(-6px);
        box-shadow: 0 14px 25px rgba(130, 75, 110, 0.16);
    }

    [data-testid="stMetricValue"] {
        color: #A34F7D !important;
    }

    [data-testid="stMetricLabel"] {
        color: #60485A !important;
    }

    /* 3D STREAMLIT CARDS */

    [data-testid="stVerticalBlockBorderWrapper"] {
        background: rgba(255,255,255,0.9) !important;
        border: 1px solid #EAD5E3 !important;
        border-radius: 20px !important;
        padding: 12px;
        box-shadow: 0 8px 20px rgba(130, 75, 110, 0.08);
        transition: all 0.35s ease !important;
        transform-style: preserve-3d;
    }

    [data-testid="stVerticalBlockBorderWrapper"]:hover {
        transform: perspective(1000px)
                   translateY(-8px)
                   rotateX(2deg)
                   rotateY(-2deg);
        box-shadow: 0 18px 35px rgba(130, 75, 110, 0.18);
        border-color: #D9A9C6 !important;
    }

    /* EXPANDERS */

    [data-testid="stExpander"] {
        background-color: #FFFFFF;
        border: 1px solid #E5C9DA;
        border-radius: 14px;
    }

    /* RADIO AND CHECKBOX */

    [data-testid="stRadio"] label,
    [data-testid="stCheckbox"] label {
        color: #493746 !important;
    }

    /* DIVIDER */

    hr {
        border-color: #E8D2E0;
    }

    /* ALERTS */

    [data-testid="stAlert"] p {
        color: #493746 !important;
    }

    /* WELCOME BANNER */

    .welcome-banner {
        background: linear-gradient(
            120deg,
            #FCE7EF,
            #EEE5FA,
            #FFF0E5
        );
        border-radius: 25px;
        padding: 32px;
        border: 1px solid #EAD5E3;
        box-shadow: 0 12px 30px rgba(150, 90, 130, 0.12);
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

    /* FEATURE CAROUSEL */

    .feature-carousel {
        display: flex;
        gap: 18px;
        overflow-x: auto;
        padding: 20px 8px 28px;
        scroll-snap-type: x mandatory;
        scroll-behavior: smooth;
        -webkit-overflow-scrolling: touch;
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
            #FFFFFF,
            #FCEAF2
        );
        border: 1px solid #EAD5E3;
        box-shadow: 0 8px 20px rgba(130, 75, 110, 0.10);
        scroll-snap-align: start;
        transition: all 0.35s ease;
        transform-style: preserve-3d;
    }

    .feature-card:nth-child(even) {
        background: linear-gradient(
            145deg,
            #FFFFFF,
            #F0E8FA
        );
    }

    .feature-card:hover {
        transform: perspective(900px)
                   translateY(-10px)
                   rotateY(-5deg)
                   scale(1.03);
        box-shadow: 0 18px 30px rgba(130, 75, 110, 0.18);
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

    /* ACCESSIBILITY */

    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            animation-duration: 0.01ms !important;
            transition-duration: 0.01ms !important;
            scroll-behavior: auto !important;
        }
    }

    </style>
    """, unsafe_allow_html=True)


# =====================================
# SUPABASE HEADERS
# =====================================

def headers(token=None):

    result = {
        "apikey": SUPABASE_KEY,
        "Content-Type": "application/json"
    }

    if token:
        result["Authorization"] = "Bearer " + token

    return result


# =====================================
# LOGIN
# =====================================

def login_user(email, password):

    response = requests.post(
        AUTH_URL + "/token?grant_type=password",
        headers=headers(),
        json={
            "email": email,
            "password": password
        },
        timeout=20
    )

    if response.status_code == 200:
        return response.json()

    try:
        message = (
            response.json().get("msg")
            or response.json().get("message")
            or response.json().get("error_description")
        )
    except Exception:
        message = response.text

    raise Exception(message or "Login failed.")


# =====================================
# REGISTRATION
# =====================================

def register_user(name, email, password):

    response = requests.post(
        AUTH_URL + "/signup",
        headers=headers(),
        json={
            "email": email,
            "password": password,
            "data": {"name": name}
        },
        timeout=20
    )

    if response.status_code not in (200, 201):

        try:
            message = (
                response.json().get("msg")
                or response.json().get("message")
            )
        except Exception:
            message = response.text

        raise Exception(message or "Registration failed.")

    return response.json()


# =====================================
# GET RECORDS
# =====================================

def get_items():

    response = requests.get(
        REST_URL + "/items",
        headers=headers(st.session_state.token),
        params={
            "select": "*",
            "user_id": "eq." + st.session_state.user_id,
            "order": "created_at.desc"
        },
        timeout=20
    )

    if response.status_code != 200:
        raise Exception(response.text)

    return response.json()


# =====================================
# ADD RECORD
# =====================================

def add_item(item):

    response = requests.post(
        REST_URL + "/items",
        headers={
            **headers(st.session_state.token),
            "Prefer": "return=representation"
        },
        json=item,
        timeout=20
    )

    if response.status_code not in (200, 201):
        raise Exception(response.text)


# =====================================
# UPDATE RECORD
# =====================================

def update_item(item_id, data):

    response = requests.patch(
        REST_URL + "/items",
        headers={
            **headers(st.session_state.token),
            "Prefer": "return=representation"
        },
        params={
            "id": "eq." + str(item_id),
            "user_id": "eq." + st.session_state.user_id
        },
        json=data,
        timeout=20
    )

    if response.status_code not in (200, 204):
        raise Exception(response.text)


# =====================================
# DELETE RECORD
# =====================================

def delete_item(item_id):

    response = requests.delete(
        REST_URL + "/items",
        headers=headers(st.session_state.token),
        params={
            "id": "eq." + str(item_id),
            "user_id": "eq." + st.session_state.user_id
        },
        timeout=20
    )

    if response.status_code not in (200, 204):
        raise Exception(response.text)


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

        <p style="color:#60485A;font-size:16px;">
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

                st.write("Sign in to manage your beautiful home.")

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
                                    "Please enter your email and password."
                                )

                            else:

                                result = login_user(
                                    email,
                                    password
                                )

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

                st.write("Start organizing your home today.")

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

                                if result.get("session"):

                                    user = result.get("user", {})

                                    st.session_state.token = (
                                        result["session"]["access_token"]
                                    )

                                    st.session_state.user_id = user["id"]
                                    st.session_state.name = name

                                    st.rerun()

                                else:

                                    st.success(
                                        "Account created! Verify your email and then log in."
                                    )

                        except Exception as error:
                            st.error(str(error))


# =====================================
# DASHBOARD
# =====================================

def show_dashboard(items):

    st.markdown("""
    <div class="welcome-banner">
        <div style="font-size:48px;">🏡 ✨</div>
        <h1 style="color:#925477;">Welcome to Your Home ♡</h1>
        <p style="color:#60485A;font-size:17px;">
            A little organization makes every day more beautiful.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.write("")

    st.subheader(
        "Hello, " + st.session_state.name + "! 💗"
    )

    st.write("Here is your home management overview.")

    total = len(items)

    tasks = sum(
        1 for x in items if x["kind"] == "task"
    )

    groceries = sum(
        1 for x in items if x["kind"] == "grocery"
    )

    expenses = sum(
        float(x.get("amount") or 0)
        for x in items if x["kind"] == "expense"
    )

    a, b, c, d = st.columns(4)

    a.metric("♡ Total Records", total)
    b.metric("✿ Tasks", tasks)
    c.metric("🛒 Groceries", groceries)
    d.metric("₹ Expenses", format(expenses, ".2f"))

    st.divider()

    st.subheader("Explore Your Home ✨")

    st.caption(
        "Scroll horizontally to explore all your home management features →"
    )

    st.markdown("""
    <div class="feature-carousel">

        <div class="feature-card">
            <div class="feature-icon">📝</div>
            <div class="feature-title">Daily Tasks</div>
            <div class="feature-description">
                Organize your daily responsibilities and stay productive.
            </div>
        </div>

        <div class="feature-card">
            <div class="feature-icon">🛒</div>
            <div class="feature-title">Groceries</div>
            <div class="feature-description">
                Keep your shopping lists organized and updated.
            </div>
        </div>

        <div class="feature-card">
            <div class="feature-icon">💗</div>
            <div class="feature-title">Expenses</div>
            <div class="feature-description">
                Track household spending and manage your budget.
            </div>
        </div>

        <div class="feature-card">
            <div class="feature-icon">📦</div>
            <div class="feature-title">Inventory</div>
            <div class="feature-description">
                Keep track of products and household essentials.
            </div>
        </div>

        <div class="feature-card">
            <div class="feature-icon">🛋️</div>
            <div class="feature-title">Room Organizer</div>
            <div class="feature-description">
                Create clean, organized and beautiful spaces.
            </div>
        </div>

        <div class="feature-card">
            <div class="feature-icon">🍓</div>
            <div class="feature-title">Meal Planner</div>
            <div class="feature-description">
                Plan delicious meals and organize your food routine.
            </div>
        </div>

        <div class="feature-card">
            <div class="feature-icon">🪴</div>
            <div class="feature-title">Maintenance</div>
            <div class="feature-description">
                Keep your home fresh and well maintained.
            </div>
        </div>

    </div>
    """, unsafe_allow_html=True)

    st.divider()

    st.subheader("A Little Reminder ♡")

    st.info(
        "A peaceful home starts with small, organized steps. "
        "Take one task at a time and enjoy your day!"
    )


# =====================================
# MODULE PAGES
# =====================================

def show_module(module_name, kind, items):

    st.markdown(
        f"""
        <div class="welcome-banner">
            <h1 style="color:#925477;">{module_name} ♡</h1>
            <p style="color:#60485A;">
                Manage and organize your home with ease.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    with st.expander("➕ Add New Record", expanded=True):

        with st.form("add_" + kind):

            title = st.text_input("Title")

            category = st.text_input("Category")

            amount = st.number_input(
                "Amount (₹), if applicable",
                min_value=0.0,
                value=0.0,
                step=10.0
            )

            due_date = st.date_input(
                "Date",
                value=date.today()
            )

            status = st.selectbox(
                "Status",
                ["Pending", "In Progress", "Completed"]
            )

            notes = st.text_area("Notes")

            submitted = st.form_submit_button(
                "♡ Save Record",
                use_container_width=True
            )

            if submitted:

                if not title.strip():

                    st.warning("Please enter a title.")

                else:

                    try:

                        add_item({
                            "user_id": st.session_state.user_id,
                            "kind": kind,
                            "title": title.strip(),
                            "category": category,
                            "amount": amount,
                            "due_date": str(due_date),
                            "status": status,
                            "notes": notes
                        })

                        st.success("Record saved successfully! ♡")
                        st.rerun()

                    except Exception as error:
                        st.error("Unable to save: " + str(error))

    st.divider()

    st.subheader("Your Saved Records")

    module_items = [
        x for x in items if x["kind"] == kind
    ]

    if not module_items:

        st.info("No records added yet. Add your first record above!")

        return

    for item in module_items:

        with st.container(border=True):

            st.subheader(item["title"])

            st.write(
                "Category: " + str(item.get("category") or "Not specified")
            )

            st.write(
                "Amount: ₹" + str(item.get("amount") or 0)
            )

            st.write(
                "Date: " + str(item.get("due_date") or "Not specified")
            )

            st.write(
                "Notes: " + str(item.get("notes") or "No notes")
            )

            statuses = [
                "Pending",
                "In Progress",
                "Completed"
            ]

            current_status = item.get("status") or "Pending"

            selected_status = st.selectbox(
                "Update Status",
                statuses,
                index=(
                    statuses.index(current_status)
                    if current_status in statuses
                    else 0
                ),
                key="status_" + str(item["id"])
            )

            col1, col2 = st.columns(2)

            with col1:

                if st.button(
                    "Update",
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
                    "Delete",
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

    if not SUPABASE_URL or not SUPABASE_KEY:

        st.error(
            "Supabase configuration is missing. "
            "Please check Streamlit Secrets."
        )

        st.stop()

    if "token" not in st.session_state:
        st.session_state.token = None

    if "user_id" not in st.session_state:
        st.session_state.user_id = None

    if "name" not in st.session_state:
        st.session_state.name = ""

    if not st.session_state.token:

        show_login()

        return

    # SIDEBAR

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

        if st.button("Logout", use_container_width=True):

            st.session_state.token = None
            st.session_state.user_id = None
            st.session_state.name = ""

            st.rerun()

    # LOAD DATA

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
            "Unable to connect to your records: " + str(error)
        )


main()
