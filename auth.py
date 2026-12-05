import hashlib
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "database" / "hospital.db"

def _hash(pwd: str) -> str:
    return hashlib.sha256(pwd.encode("utf-8")).hexdigest()

ROLE_PAGES = {
    "Admin": [
        "📊 Dashboard", "👤 Patients", "🩺 Doctors", "📅 Appointments",
        "🚨 Emergency", "🛏️ Beds", "💊 Pharmacy", "💳 Billing", "📈 Reports", "⚙️ Settings"
    ],
    "Administrator": [
        "📊 Dashboard", "👤 Patients", "🩺 Doctors", "📅 Appointments",
        "🚨 Emergency", "🛏️ Beds", "💊 Pharmacy", "💳 Billing", "📈 Reports", "⚙️ Settings"
    ],
    "Doctor": [
        "📊 Dashboard", "👤 Patients", "🩺 Doctors", "📅 Appointments",
        "🚨 Emergency", "🛏️ Beds", "⚙️ Settings"
    ],
    "Receptionist": [
        "📊 Dashboard", "👤 Patients", "📅 Appointments",
        "💊 Pharmacy", "💳 Billing", "⚙️ Settings"
    ],
}

def _ensure_users_table():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS staff_users (
                username TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL,
                name TEXT NOT NULL,
                role TEXT NOT NULL
            )
        """)
        defaults = [
            ("admin", _hash("admin123"), "Admin", "Admin"),
            ("doctor", _hash("doc123"), "Dr. Khan", "Doctor"),
            ("receptionist", _hash("rec123"), "Front Desk", "Receptionist"),
        ]
        for u, h, n, r in defaults:
            con.execute(
                "INSERT OR IGNORE INTO staff_users(username,password_hash,name,role) VALUES(?,?,?,?)",
                (u, h, n, r)
            )

def get_all_users():
    _ensure_users_table()
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(
            "SELECT username, name, role FROM staff_users ORDER BY role, username"
        ).fetchall()]

def add_staff_user(username: str, password: str, name: str, role: str):
    _ensure_users_table()
    clean_u = username.strip().lower()
    if not clean_u or not password.strip() or not name.strip():
        raise ValueError("Username, password, and name are required.")
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            "INSERT INTO staff_users(username,password_hash,name,role) VALUES(?,?,?,?)",
            (clean_u, _hash(password), name.strip(), role)
        )

def delete_staff_user(username: str):
    _ensure_users_table()
    clean_u = username.strip().lower()
    if clean_u == "admin":
        raise ValueError("Default admin account cannot be deleted.")
    with sqlite3.connect(DB_PATH) as con:
        con.execute("DELETE FROM staff_users WHERE username=?", (clean_u,))

def verify_login(role_tab: str, username: str, password: str):
    _ensure_users_table()
    key = username.strip().lower()
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        row = con.execute("SELECT * FROM staff_users WHERE username=?", (key,)).fetchone()
    if row and row["password_hash"] == _hash(password):
        assigned_role = role_tab if role_tab in ROLE_PAGES else row["role"]
        return {
            "username": row["username"],
            "name": row["name"],
            "role": assigned_role,
            "allowed_pages": ROLE_PAGES[assigned_role]
        }
    return None