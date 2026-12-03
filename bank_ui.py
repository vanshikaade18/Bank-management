"""Bank Management System - Tkinter GUI.

Uses the same data.json format as the original console program, so existing
accounts keep working. Run with:  python bank_ui.py
"""
import json
import os
import random
import re
import string
import tkinter as tk
from tkinter import messagebox, ttk

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")
MAX_DEPOSIT = 10000


# --------------------------------------------------------------------------
# Backend (no input()/print() - raises ValueError with a friendly message)
# --------------------------------------------------------------------------
class Bank:
    def __init__(self, db_file=DB_FILE):
        self.db_file = db_file
        self.data = self._load()

    # ---- storage ----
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

    # ---- helpers ----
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

    @staticmethod
    def _check_amount(v):
        try:
            amount = int(str(v).strip())
        except ValueError:
            raise ValueError("Amount must be a whole number.")
        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")
        return amount

    def find(self, account_no, pin):
        account_no = account_no.strip()
        pin = str(pin).strip()
        for u in self.data:
            if u["accountNo."] == account_no and str(u["pin"]).zfill(4) == pin:
                return u
        raise ValueError("No such account exists (check account number and PIN).")

    # ---- operations ----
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
        amount = self._check_amount(amount)
        if amount > MAX_DEPOSIT:
            raise ValueError(f"You can deposit at most {MAX_DEPOSIT} at a time.")
        user["balance"] += amount
        self._save()
        return user["balance"]

    def withdraw(self, account_no, pin, amount):
        user = self.find(account_no, pin)
        amount = self._check_amount(amount)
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
# GUI
# --------------------------------------------------------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Bank Management System")
        self.geometry("560x560")
        self.minsize(520, 520)
        self.bank = Bank()

        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Title.TLabel", font=("Segoe UI", 16, "bold"))
        style.configure("Hint.TLabel", foreground="#666666")
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), padding=6)

        ttk.Label(self, text="Bank Management System",
                  style="Title.TLabel").pack(pady=(14, 6))

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self._tab_create(nb)
        self._tab_money(nb, "Deposit", self._do_deposit,
                        f"Max {MAX_DEPOSIT} per deposit")
        self._tab_money(nb, "Withdraw", self._do_withdraw, "")
        self._tab_details(nb)
        self._tab_update(nb)
        self._tab_delete(nb)

    # ---- widget helpers ----
    def _new_tab(self, nb, title):
        frame = ttk.Frame(nb, padding=20)
        frame.columnconfigure(1, weight=1)
        nb.add(frame, text=title)
        return frame

    def _field(self, parent, row, label, show=None):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w",
                                           pady=5, padx=(0, 12))
        var = tk.StringVar()
        ttk.Entry(parent, textvariable=var, show=show or "").grid(
            row=row, column=1, sticky="ew", pady=5)
        return var

    def _login(self, parent, start_row=0):
        acc = self._field(parent, start_row, "Account number")
        pin = self._field(parent, start_row + 1, "4-digit PIN", show="*")
        return acc, pin

    def _button(self, parent, row, text, command):
        ttk.Button(parent, text=text, command=command,
                   style="Accent.TButton").grid(
            row=row, column=0, columnspan=2, pady=(16, 0), sticky="ew")

    @staticmethod
    def _clear(*vars_):
        for v in vars_:
            v.set("")

    def _safe(self, fn):
        """Run fn(); show ValueErrors as a friendly error dialog."""
        try:
            return fn()
        except ValueError as err:
            messagebox.showerror("Error", str(err), parent=self)
        except OSError as err:
            messagebox.showerror("File error", f"Could not access data file:\n{err}",
                                 parent=self)
        return None

    # ---- tabs ----
    def _tab_create(self, nb):
        f = self._new_tab(nb, "Create Account")
        self.c_name = self._field(f, 0, "Full name")
        self.c_age = self._field(f, 1, "Age")
        self.c_contact = self._field(f, 2, "Contact (10 digits)")
        self.c_email = self._field(f, 3, "Email")
        self.c_pin = self._field(f, 4, "4-digit PIN", show="*")
        self.c_pin2 = self._field(f, 5, "Confirm PIN", show="*")
        ttk.Label(f, text="You must be 18 or older to open an account.",
                  style="Hint.TLabel").grid(row=6, column=0, columnspan=2,
                                            sticky="w", pady=(6, 0))
        self._button(f, 7, "Create Account", self._do_create)

    def _do_create(self):
        if self.c_pin.get() != self.c_pin2.get():
            messagebox.showerror("Error", "PINs do not match.", parent=self)
            return
        info = self._safe(lambda: self.bank.create_account(
            self.c_name.get(), self.c_age.get(), self.c_contact.get(),
            self.c_email.get(), self.c_pin.get()))
        if info:
            messagebox.showinfo(
                "Account created",
                f"Bank account created successfully!\n\n"
                f"Name: {info['name']}\n"
                f"Account number: {info['accountNo.']}\n\n"
                f"Please note your account number - you need it to log in.",
                parent=self)
            self._clear(self.c_name, self.c_age, self.c_contact,
                        self.c_email, self.c_pin, self.c_pin2)

    def _tab_money(self, nb, title, handler, hint):
        f = self._new_tab(nb, title)
        acc, pin = self._login(f)
        amt = self._field(f, 2, "Amount")
        if hint:
            ttk.Label(f, text=hint, style="Hint.TLabel").grid(
                row=3, column=1, sticky="w")
        self._button(f, 4, title, lambda: handler(acc, pin, amt))

    def _do_deposit(self, acc, pin, amt):
        bal = self._safe(lambda: self.bank.deposit(acc.get(), pin.get(), amt.get()))
        if bal is not None:
            messagebox.showinfo("Success",
                                f"Money deposited successfully.\nNew balance: {bal}",
                                parent=self)
            self._clear(amt)

    def _do_withdraw(self, acc, pin, amt):
        bal = self._safe(lambda: self.bank.withdraw(acc.get(), pin.get(), amt.get()))
        if bal is not None:
            messagebox.showinfo("Success",
                                f"Money withdrawn successfully.\nNew balance: {bal}",
                                parent=self)
            self._clear(amt)

    def _tab_details(self, nb):
        f = self._new_tab(nb, "Show Details")
        self.d_acc, self.d_pin = self._login(f)
        self._button(f, 2, "Show Details", self._do_details)
        self.tree = ttk.Treeview(f, columns=("field", "value"), show="headings",
                                 height=8)
        self.tree.heading("field", text="Field")
        self.tree.heading("value", text="Value")
        self.tree.column("field", width=120, anchor="w")
        self.tree.column("value", width=260, anchor="w")
        self.tree.grid(row=3, column=0, columnspan=2, sticky="nsew", pady=(16, 0))

    def _do_details(self):
        user = self._safe(lambda: self.bank.find(self.d_acc.get(), self.d_pin.get()))
        self.tree.delete(*self.tree.get_children())
        if user:
            for key, value in user.items():
                if key == "pin":
                    value = "****"
                self.tree.insert("", "end", values=(key, value))

    def _tab_update(self, nb):
        f = self._new_tab(nb, "Update Details")
        self.u_acc, self.u_pin = self._login(f)
        ttk.Label(f, text="Fill only the fields you want to change. "
                          "Account number and balance cannot be changed.",
                  style="Hint.TLabel", wraplength=440).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(10, 4))
        self.u_name = self._field(f, 3, "New name")
        self.u_age = self._field(f, 4, "New age")
        self.u_contact = self._field(f, 5, "New contact")
        self.u_email = self._field(f, 6, "New email")
        self.u_newpin = self._field(f, 7, "New PIN", show="*")
        self._button(f, 8, "Update Details", self._do_update)

    def _do_update(self):
        user = self._safe(lambda: self.bank.update_details(
            self.u_acc.get(), self.u_pin.get(), self.u_name.get(),
            self.u_age.get(), self.u_contact.get(), self.u_email.get(),
            self.u_newpin.get()))
        if user:
            messagebox.showinfo("Success", "Details updated successfully.",
                                parent=self)
            self._clear(self.u_name, self.u_age, self.u_contact, self.u_email)
            if self.u_newpin.get().strip():
                self.u_pin.set(self.u_newpin.get().strip())
            self.u_newpin.set("")

    def _tab_delete(self, nb):
        f = self._new_tab(nb, "Delete Account")
        self.x_acc, self.x_pin = self._login(f)
        ttk.Label(f, text="Warning: deleting an account is permanent.",
                  foreground="#b00020").grid(row=2, column=0, columnspan=2,
                                             sticky="w", pady=(10, 0))
        self._button(f, 3, "Delete Account", self._do_delete)

    def _do_delete(self):
        # Verify credentials first so the confirmation is only shown for real accounts.
        if self._safe(lambda: self.bank.find(self.x_acc.get(), self.x_pin.get())) is None:
            return
        if not messagebox.askyesno(
                "Confirm", "Are you sure you want to delete your account?",
                icon="warning", parent=self):
            return
        self._safe(lambda: self.bank.delete(self.x_acc.get(), self.x_pin.get()))
        messagebox.showinfo("Deleted", "User deleted successfully.", parent=self)
        self._clear(self.x_acc, self.x_pin)


if __name__ == "__main__":
    App().mainloop()