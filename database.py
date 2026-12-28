"""
database.py — SQLite Database Manager for Roast & Bloom Cafe
Stores customers, ongoing offers, and a log of every automated message sent.
"""

import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "cafe_customers.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist and seed sample data for first-time setup."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT DEFAULT '',
            birth_month INTEGER NOT NULL,
            birth_day INTEGER NOT NULL,
            favorite_drink TEXT DEFAULT '',
            opt_in INTEGER NOT NULL DEFAULT 1,
            welcome_code TEXT NOT NULL,
            visits INTEGER NOT NULL DEFAULT 1,
            last_birthday_sent_year INTEGER DEFAULT NULL,
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS offers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            code TEXT NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS message_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            customer_name TEXT NOT NULL,
            channel TEXT NOT NULL,
            message_type TEXT NOT NULL,
            recipient TEXT NOT NULL,
            content TEXT NOT NULL,
            status TEXT NOT NULL,
            sent_at TEXT NOT NULL
        )
    """)

    # Seed sample offers if empty
    if cur.execute("SELECT COUNT(*) FROM offers").fetchone()[0] == 0:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        sample_offers = [
            (
                "Monsoon Brew & Bake Combo",
                "Pair any hot latte or filter coffee with a freshly baked butter croissant for ₹249.",
                "RAINY249",
                1,
                now,
            ),
            (
                "Midweek Cold Brew Happy Hour",
                "20% off all iced coffees and cold brews every Wednesday from 2 PM to 5 PM.",
                "CHILL20",
                1,
                now,
            ),
        ]
        cur.executemany(
            "INSERT INTO offers (title, description, code, is_active, created_at) VALUES (?, ?, ?, ?, ?)",
            sample_offers,
        )

    # Seed sample customers if empty (including one whose birthday is TODAY!)
    if cur.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 0:
        today = datetime.now()
        now_str = today.strftime("%Y-%m-%d %H:%M")
        sample_customers = [
            (
                "Aarav Sharma",
                "+91 98765 43210",
                "aarav@example.com",
                today.month,
                today.day,
                "Iced Hazelnut Latte",
                1,
                "WELCOME-AARAV10",
                4,
                None,
                now_str,
            ),
            (
                "Priya Nair",
                "+91 98111 22334",
                "priya.nair@example.com",
                (today.month % 12) + 1,
                15,
                "Cappuccino",
                1,
                "WELCOME-PRIYA10",
                7,
                None,
                now_str,
            ),
            (
                "Rohan Verma",
                "+91 99001 55667",
                "rohan.v@example.com",
                today.month,
                today.day,
                "South Indian Filter Coffee",
                1,
                "WELCOME-ROHAN10",
                2,
                None,
                now_str,
            ),
            (
                "Meera Iyer",
                "+91 97654 11223",
                "",
                5,
                22,
                "Matcha Oat Latte",
                0,
                "WELCOME-MEERA10",
                1,
                None,
                now_str,
            ),
        ]
        cur.executemany(
            """
            INSERT INTO customers
            (name, phone, email, birth_month, birth_day, favorite_drink, opt_in, welcome_code, visits, last_birthday_sent_year, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            sample_customers,
        )

    conn.commit()
    conn.close()


def add_customer(name, phone, email, birth_month, birth_day, favorite_drink="", opt_in=True):
    conn = get_connection()
    cur = conn.cursor()
    clean_first = "".join(c for c in name.split()[0].upper() if c.isalnum())[:8] or "VIP"
    welcome_code = f"WELCOME-{clean_first}10"
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    cur.execute(
        """
        INSERT INTO customers
        (name, phone, email, birth_month, birth_day, favorite_drink, opt_in, welcome_code, visits, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
        """,
        (
            name.strip(),
            phone.strip(),
            email.strip(),
            int(birth_month),
            int(birth_day),
            favorite_drink.strip(),
            1 if opt_in else 0,
            welcome_code,
            now_str,
        ),
    )
    customer_id = cur.lastrowid
    conn.commit()
    row = dict(cur.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone())
    conn.close()
    return row


def list_customers():
    conn = get_connection()
    rows = [dict(r) for r in conn.execute("SELECT * FROM customers ORDER BY id DESC").fetchall()]
    conn.close()
    return rows


def increment_visit(customer_id):
    conn = get_connection()
    conn.execute("UPDATE customers SET visits = visits + 1 WHERE id = ?", (customer_id,))
    conn.commit()
    row = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_customer(customer_id):
    conn = get_connection()
    conn.execute("DELETE FROM customers WHERE id = ?", (customer_id,))
    conn.commit()
    conn.close()


def list_offers(active_only=False):
    conn = get_connection()
    query = "SELECT * FROM offers"
    if active_only:
        query += " WHERE is_active = 1"
    query += " ORDER BY id DESC"
    rows = [dict(r) for r in conn.execute(query).fetchall()]
    conn.close()
    return rows


def add_offer(title, description, code):
    conn = get_connection()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO offers (title, description, code, is_active, created_at) VALUES (?, ?, ?, 1, ?)",
        (title.strip(), description.strip(), code.strip().upper(), now_str),
    )
    offer_id = cur.lastrowid
    conn.commit()
    row = dict(cur.execute("SELECT * FROM offers WHERE id = ?", (offer_id,)).fetchone())
    conn.close()
    return row


def toggle_offer(offer_id):
    conn = get_connection()
    conn.execute("UPDATE offers SET is_active = CASE WHEN is_active = 1 THEN 0 ELSE 1 END WHERE id = ?", (offer_id,))
    conn.commit()
    row = conn.execute("SELECT * FROM offers WHERE id = ?", (offer_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def log_message(customer_id, customer_name, channel, message_type, recipient, content, status="SENT (SANDBOX)"):
    conn = get_connection()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute(
        """
        INSERT INTO message_logs (customer_id, customer_name, channel, message_type, recipient, content, status, sent_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (customer_id, customer_name, channel, message_type, recipient, content, status, now_str),
    )
    conn.commit()
    conn.close()


def list_logs(limit=50):
    conn = get_connection()
    rows = [dict(r) for r in conn.execute("SELECT * FROM message_logs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()]
    conn.close()
    return rows


if __name__ == "__main__":
    init_db()
    print(f"Database initialized at {DB_PATH}")
