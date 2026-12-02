
import streamlit as st
import requests
import pandas as pd
import os
from datetime import date

st.set_page_config(
    page_title="Home Harmony AI",
    page_icon="🏡",
    layout="wide"
)

# SUPABASE CONFIGURATION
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


# SUPABASE HEADERS
def headers(token=None):
    result = {
        "apikey": SUPABASE_KEY,
        "Content-Type": "application/json"
    }

    if token:
        result["Authorization"] = "Bearer " + token

    return result


# LOGIN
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


# REGISTER
def register_user(name, email, password):
    response = requests.post(
        AUTH_URL + "/signup",
        headers=headers(),
        json={
            "email": email,
            "password": password,
            "data": {
                "name": name
            }
        },
        timeout=20
    )

    if response.status_code not in (200, 201):
        try:
            message = (
                response.json().get("msg")
                or response.json().get("message")
                or response.json().get("error_description")
            )
        except Exception:
            message = response.text

        raise Exception(message or "Registration failed.")

    return response.json()


# GET ITEMS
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


# ADD ITEM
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


# UPDATE ITEM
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


# DELETE ITEM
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


# LOGIN AND REGISTRATION PAGE
def show_login():
    st.title("🏡 Home Harmony AI")
    st.subheader("Your Smart Home Organizer")

    st.write(
        "Organize your home, manage routines "
        "and simplify everyday life."
    )

    login_tab, register_tab = st.tabs(
        ["Login", "Create Account"]
    )

    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email")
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
                                "Account created! Verify your email, then log in."
                            )

                except Exception as error:
                    st.error(str(error))


# DASHBOARD
def show_dashboard(items):
    st.title("🏡 Home Dashboard")

    st.write(
        "Welcome back, "
        + st.session_state.name
        + "!"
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

    a.metric("Total Records", total)
    b.metric("Tasks", tasks)
    c.metric("Groceries", groceries)
    d.metric(
        "Total Expenses",
        "₹" + format(expenses, ".2f")
    )

    st.divider()

    st.subheader("Your Home Management Modules")

    columns = st.columns(3)

    descriptions = [
        ("📝 Tasks", "Manage daily tasks and responsibilities."),
        ("🛒 Groceries", "Organize your shopping list."),
        ("💰 Expenses", "Track your household spending."),
        ("📦 Inventory", "Manage household products."),
        ("🛋️ Room Organizer", "Organize your rooms and spaces."),
        ("🍽️ Meal Planner", "Plan your meals."),
        ("🔧 Maintenance", "Track home maintenance activities.")
    ]

    for index, (title, description) in enumerate(descriptions):
        with columns[index % 3]:
            st.info(
                "**" + title + "**\n\n" + description
            )


# MODULE PAGES
def show_module(module_name, kind, items):
    st.title(module_name)

    with st.expander(
        "➕ Add New Record",
        expanded=True
    ):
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
                [
                    "Pending",
                    "In Progress",
                    "Completed"
                ]
            )

            notes = st.text_area("Notes")

            submitted = st.form_submit_button(
                "Save Record",
                use_container_width=True
            )

            if submitted:
                if not title.strip():
                    st.warning(
                        "Please enter a title."
                    )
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

                        st.success(
                            "Record saved successfully!"
                        )

                        st.rerun()

                    except Exception as error:
                        st.error(
                            "Unable to save: " + str(error)
                        )

    st.divider()

    st.subheader("Saved Records")

    module_items = [
        x for x in items
        if x["kind"] == kind
    ]

    if not module_items:
        st.info("No records added yet.")
        return

    for item in module_items:
        with st.container(border=True):

            st.write("### " + str(item["title"]))

            st.write(
                "Category:",
                item.get("category") or "Not specified"
            )

            st.write(
                "Amount: ₹" + str(item.get("amount") or 0)
            )

            st.write(
                "Date:",
                item.get("due_date") or "Not specified"
            )

            st.write(
                "Notes:",
                item.get("notes") or "No notes"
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
                            {
                                "status": selected_status
                            }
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


# MAIN APPLICATION
def main():

    st.markdown("""
    <style>
    .stApp {
        background-color: #f5f8f2;
    }

    h1, h2, h3 {
        color: #27834c;
    }

    </style>
    """, unsafe_allow_html=True)

    if not SUPABASE_URL or not SUPABASE_KEY:
        st.error(
            "Supabase configuration is missing. "
            "Add SUPABASE_URL and SUPABASE_KEY in Streamlit Secrets."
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

    with st.sidebar:

        st.title("🏡 Home Harmony AI")

        st.write(
            "Hello, " + st.session_state.name
        )

        page = st.radio(
            "Navigation",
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
            "Unable to connect to your records: "
            + str(error)
        )


main()
