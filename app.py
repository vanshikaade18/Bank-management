"""Bank Management System - Streamlit UI.

Install:  pip install streamlit
Run:      streamlit run bank_streamlit.py

Uses the same data.json format as the original console program.
"""
import json
import os
import random
import re
import string

import streamlit as st

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")
MAX_DEPOSIT = 10000


# --------------------------------------------------------------------------
# Backend (raises ValueError with a friendly message)
# --------------------------------------------------------------------------
class Bank:
    def __init__(self, db_file=DB_FILE):
        self.db_file = db_file
        self.data = self._load()

    def _load(self):
        try:
            with open(self.db_file, "r") as fs:
                data = json.load(fs)
                return data if isinstance(data, list) else []
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    def _save(self):
        with open(self.db_file, "w") as fs:
            json.dump(self.data, fs, indent=2)

    def _generate_account_no(self):
        existing = {u["accountNo."] for u in self.data}
        while True:
            chars = (random.choices(string.digits, k=3)
                     + random.choices(string.ascii_letters, k=2)
                     + random.choices("!@#$%^&*()", k=2))
            random.shuffle(chars)
            acc = "".join(chars)
            if acc not in existing:
                return acc

    @staticmethod
    def _check_name(v):
        if not v.strip():
            raise ValueError("Name cannot be empty.")
        return v.strip()

    @staticmethod
    def _check_age(v):
        if not str(v).strip().isdigit():
            raise ValueError("Age must be a number.")
        age = int(v)
        if age < 18:
            raise ValueError("You must be at least 18 years old.")
        return age

    @staticmethod
    def _check_contact(v):
        v = str(v).strip()
        if not (v.isdigit() and len(v) == 10):
            raise ValueError("Contact must be a 10-digit number.")
        return v

    @staticmethod
    def _check_email(v):
        v = v.strip()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v):
            raise ValueError("Enter a valid email address.")
        return v

    @staticmethod
    def _check_pin(v):
        v = str(v).strip()
        if not (v.isdigit() and len(v) == 4):
            raise ValueError("PIN must be exactly 4 digits.")
        return v

    def find(self, account_no, pin):
        account_no = account_no.strip()
        pin = str(pin).strip()
        for u in self.data:
            if u["accountNo."] == account_no and str(u["pin"]).zfill(4) == pin:
                return u
        raise ValueError("No such account exists (check account number and PIN).")

    def create_account(self, name, age, contact, email, pin):
        info = {
            "name": self._check_name(name),
            "age": self._check_age(age),
            "contact": self._check_contact(contact),
            "email": self._check_email(email),
            "pin": self._check_pin(pin),
            "accountNo.": self._generate_account_no(),
            "balance": 0,
        }
        self.data.append(info)
        self._save()
        return info

    def deposit(self, account_no, pin, amount):
        user = self.find(account_no, pin)
        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")
        if amount > MAX_DEPOSIT:
            raise ValueError(f"You can deposit at most {MAX_DEPOSIT} at a time.")
        user["balance"] += amount
        self._save()
        return user["balance"]

    def withdraw(self, account_no, pin, amount):
        user = self.find(account_no, pin)
        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")
        if amount > user["balance"]:
            raise ValueError("Insufficient funds.")
        user["balance"] -= amount
        self._save()
        return user["balance"]

    def update_details(self, account_no, pin, name="", age="", contact="",
                       email="", new_pin=""):
        user = self.find(account_no, pin)
        changes = {}
        if name.strip():
            changes["name"] = self._check_name(name)
        if age.strip():
            changes["age"] = self._check_age(age)
        if contact.strip():
            changes["contact"] = self._check_contact(contact)
        if email.strip():
            changes["email"] = self._check_email(email)
        if new_pin.strip():
            changes["pin"] = self._check_pin(new_pin)
        if not changes:
            raise ValueError("Nothing to update - fill in at least one field.")
        user.update(changes)
        self._save()
        return user

    def delete(self, account_no, pin):
        user = self.find(account_no, pin)
        self.data.remove(user)
        self._save()


# --------------------------------------------------------------------------
# UI helpers
# --------------------------------------------------------------------------
st.set_page_config(page_title="Bank Management System", page_icon="🏦",
                   layout="centered")

if "bank" not in st.session_state:
    st.session_state.bank = Bank()
bank: Bank = st.session_state.bank


def run(action):
    """Run action(); show ValueErrors as st.error. Returns result or None."""
    try:
        return action()
    except ValueError as err:
        st.error(str(err))
    except OSError as err:
        st.error(f"Could not access data file: {err}")
    return None


def login_fields(prefix):
    c1, c2 = st.columns(2)
    acc = c1.text_input("Account number", key=f"{prefix}_acc")
    pin = c2.text_input("4-digit PIN", type="password", max_chars=4,
                        key=f"{prefix}_pin")
    return acc, pin


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------
def page_create():
    st.subheader("Create a new account")
    with st.form("create_form", clear_on_submit=False):
        name = st.text_input("Full name")
        c1, c2 = st.columns(2)
        age = c1.number_input("Age", min_value=0, max_value=120, value=18, step=1)
        contact = c2.text_input("Contact (10 digits)", max_chars=10)
        email = st.text_input("Email")
        c3, c4 = st.columns(2)
        pin = c3.text_input("4-digit PIN", type="password", max_chars=4)
        pin2 = c4.text_input("Confirm PIN", type="password", max_chars=4)
        submitted = st.form_submit_button("Create account", type="primary",
                                          use_container_width=True)
    if submitted:
        if pin != pin2:
            st.error("PINs do not match.")
            return
        info = run(lambda: bank.create_account(name, str(int(age)), contact,
                                               email, pin))
        if info:
            st.success("Bank account created successfully!")
            st.balloons()
            st.write("**Save your account number - you need it to log in:**")
            st.code(info["accountNo."], language=None)
            st.caption(f"Name: {info['name']}  |  Age: {info['age']}  |  "
                       f"Email: {info['email']}")


def page_money(kind):
    st.subheader(f"{kind} money")
    if kind == "Deposit":
        st.caption(f"Maximum {MAX_DEPOSIT} per deposit.")
    with st.form(f"{kind.lower()}_form", clear_on_submit=True):
        acc, pin = login_fields(kind.lower())
        amount = st.number_input("Amount", min_value=0, step=100, value=0)
        submitted = st.form_submit_button(kind, type="primary",
                                          use_container_width=True)
    if submitted:
        fn = bank.deposit if kind == "Deposit" else bank.withdraw
        bal = run(lambda: fn(acc, pin, int(amount)))
        if bal is not None:
            verb = "deposited" if kind == "Deposit" else "withdrawn"
            st.success(f"Money {verb} successfully.")
            st.metric("New balance", f"{bal:,}")


def page_details():
    st.subheader("Account details")
    with st.form("details_form"):
        acc, pin = login_fields("details")
        submitted = st.form_submit_button("Show details", type="primary",
                                          use_container_width=True)
    if submitted:
        user = run(lambda: bank.find(acc, pin))
        if user:
            st.metric("Balance", f"{user['balance']:,}")
            rows = {k: ("****" if k == "pin" else v) for k, v in user.items()}
            st.table({"Field": list(rows.keys()),
                      "Value": [str(v) for v in rows.values()]})


def page_update():
    st.subheader("Update details")
    st.caption("Fill only the fields you want to change. "
               "Account number and balance cannot be changed.")
    with st.form("update_form", clear_on_submit=True):
        acc, pin = login_fields("update")
        st.divider()
        name = st.text_input("New name")
        c1, c2 = st.columns(2)
        age = c1.text_input("New age")
        contact = c2.text_input("New contact", max_chars=10)
        email = st.text_input("New email")
        new_pin = st.text_input("New PIN", type="password", max_chars=4)
        submitted = st.form_submit_button("Update details", type="primary",
                                          use_container_width=True)
    if submitted:
        user = run(lambda: bank.update_details(acc, pin, name, age, contact,
                                               email, new_pin))
        if user:
            st.success("Details updated successfully.")


def page_delete():
    st.subheader("Delete account")
    st.warning("Deleting an account is permanent and cannot be undone.")
    with st.form("delete_form", clear_on_submit=True):
        acc, pin = login_fields("delete")
        confirm = st.checkbox("Yes, I'm sure I want to delete my account")
        submitted = st.form_submit_button("Delete account", type="primary",
                                          use_container_width=True)
    if submitted:
        if not confirm:
            st.info("Deletion cancelled - tick the confirmation box to proceed.")
            return
        if run(lambda: (bank.delete(acc, pin), True)[1]):
            st.success("User deleted successfully.")


# --------------------------------------------------------------------------
# Layout
# --------------------------------------------------------------------------
st.title("🏦 Bank Management System")

with st.sidebar:
    st.header("Menu")
    page = st.radio(
        "Choose an action",
        ["Create Account", "Deposit", "Withdraw", "Show Details",
         "Update Details", "Delete Account"],
        label_visibility="collapsed",
    )
    st.divider()
    st.metric("Total accounts", len(bank.data))

if page == "Create Account":
    page_create()
elif page == "Deposit":
    page_money("Deposit")
elif page == "Withdraw":
    page_money("Withdraw")
elif page == "Show Details":
    page_details()
elif page == "Update Details":
    page_update()
else:
    page_delete()