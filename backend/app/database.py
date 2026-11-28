import os
import re
import sqlite3
import urllib.parse
from datetime import datetime, timedelta

DB_PATH = os.getenv("DB_PATH", "/app/data/bolkhata.db")


def get_connection() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def normalize_indian_phone(raw_phone: str) -> str:
    digits = re.sub(r"\D", "", raw_phone)
    if len(digits) == 10:
        return f"91{digits}"
    if len(digits) == 11 and digits.startswith("0"):
        return f"91{digits[1:]}"
    return digits


def init_db() -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            phone TEXT NOT NULL,
            balance_due INTEGER NOT NULL DEFAULT 0,
            last_activity TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            customer_name TEXT NOT NULL,
            tx_type TEXT NOT NULL,
            amount INTEGER NOT NULL,
            note TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(customer_id) REFERENCES customers(id)
        )
        """
    )

    cur.execute("SELECT COUNT(*) FROM customers")
    if cur.fetchone()[0] == 0:
        today = datetime.now().strftime("%Y-%m-%d")
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

        seed_customers = [
            ("Ramesh", "919876543210", 450, f"{today} 10:15"),
            ("Suresh", "919876543211", 1200, f"{yesterday} 18:40"),
            ("Anita", "919876543212", 320, f"{today} 12:05"),
            ("Imran", "919876543213", 850, f"{yesterday} 16:20"),
            ("Kavita", "919876543214", 0, f"{today} 09:30"),
        ]
        cur.executemany(
            "INSERT INTO customers (name, phone, balance_due, last_activity) VALUES (?, ?, ?, ?)",
            seed_customers,
        )

        seed_tx = [
            (1, "Ramesh", "CREDIT", 450, "Ration & oil udhaar", f"{today} 10:15"),
            (2, "Suresh", "CREDIT", 1200, "Monthly grocery udhaar", f"{yesterday} 18:40"),
            (3, "Anita", "CREDIT", 320, "Milk & bread udhaar", f"{today} 12:05"),
            (5, "Kavita", "PAYMENT", 500, "Cash jama settled", f"{today} 09:30"),
            (4, "Imran", "PAYMENT", 1100, "UPI payment received", f"{yesterday} 16:20"),
        ]
        cur.executemany(
            """
            INSERT INTO transactions (customer_id, customer_name, tx_type, amount, note, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            seed_tx,
        )

    conn.commit()
    conn.close()


def fetch_customers_raw() -> list[dict]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM customers ORDER BY balance_due DESC, name ASC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_customer_phone(customer_id: int, raw_phone: str) -> dict:
    clean_phone = normalize_indian_phone(raw_phone)
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE customers SET phone = ? WHERE id = ?", (clean_phone, customer_id))
    conn.commit()
    row = cur.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
    conn.close()
    msg = build_reminder_text(row["name"], row["balance_due"])
    return {
        "id": row["id"],
        "name": row["name"],
        "phone": row["phone"],
        "whatsapp_url": f"https://wa.me/{row['phone']}?text={urllib.parse.quote(msg)}",
    }


def commit_transaction(customer_name: str, tx_type: str, amount: int, note: str) -> dict:
    conn = get_connection()
    cur = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    clean_name = customer_name.strip().capitalize()

    row = cur.execute("SELECT * FROM customers WHERE LOWER(name) = LOWER(?)", (clean_name,)).fetchone()
    if row is None:
        cur.execute(
            "INSERT INTO customers (name, phone, balance_due, last_activity) VALUES (?, ?, ?, ?)",
            (clean_name, "", 0, now_str),
        )
        customer_id = cur.lastrowid
        current_balance = 0
    else:
        customer_id = row["id"]
        clean_name = row["name"]
        current_balance = row["balance_due"]

    if tx_type == "CREDIT":
        new_balance = current_balance + amount
    else:
        new_balance = max(0, current_balance - amount)

    cur.execute(
        "UPDATE customers SET balance_due = ?, last_activity = ? WHERE id = ?",
        (new_balance, now_str, customer_id),
    )

    cur.execute(
        """
        INSERT INTO transactions (customer_id, customer_name, tx_type, amount, note, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (customer_id, clean_name, tx_type, amount, note, now_str),
    )
    tx_id = cur.lastrowid
    conn.commit()
    conn.close()

    return {
        "id": tx_id,
        "customer_id": customer_id,
        "customer_name": clean_name,
        "tx_type": tx_type,
        "amount": amount,
        "new_balance": new_balance,
        "created_at": now_str,
    }


def build_reminder_text(name: str, balance: int) -> str:
    return (
        f"Namaste {name} ji, Gupta Kirana Store se yaad dilana tha ki aapka "
        f"₹{balance} ka udhaar balance baaki hai. Suvidha anusar jama kar dein. Dhanyavaad."
    )


def get_dashboard_data() -> dict:
    conn = get_connection()
    today = datetime.now().strftime("%Y-%m-%d")
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

    customers_rows = conn.execute(
        "SELECT * FROM customers ORDER BY balance_due DESC, last_activity DESC"
    ).fetchall()

    tx_rows = conn.execute(
        "SELECT * FROM transactions ORDER BY id DESC LIMIT 15"
    ).fetchall()

    collected_today = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE tx_type = 'PAYMENT' AND created_at LIKE ?",
        (f"{today}%",),
    ).fetchone()[0]

    collected_yesterday = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE tx_type = 'PAYMENT' AND created_at LIKE ?",
        (f"{yesterday}%",),
    ).fetchone()[0]

    credit_issued_today = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE tx_type = 'CREDIT' AND created_at LIKE ?",
        (f"{today}%",),
    ).fetchone()[0]

    conn.close()

    customers = []
    total_pending = 0
    active_credit = 0

    for c in customers_rows:
        bal = c["balance_due"]
        total_pending += bal
        if bal > 0:
            active_credit += 1
        msg = build_reminder_text(c["name"], bal)
        phone = c["phone"] or ""
        wa_target = phone if phone else ""
        customers.append(
            {
                "id": c["id"],
                "name": c["name"],
                "phone": phone,
                "balance_due": bal,
                "last_activity": c["last_activity"],
                "reminder_message": msg,
                "whatsapp_url": f"https://wa.me/{wa_target}?text={urllib.parse.quote(msg)}",
            }
        )

    has_llm_key = bool(os.getenv("GEMINI_API_KEY") or os.getenv("OPENAI_API_KEY"))
    engine_mode = (
        "Hybrid Hinglish + LLM Mode Active"
        if has_llm_key
        else "Local Hinglish Voice Engine Active (Zero-Key Mode)"
    )

    return {
        "engine_mode": engine_mode,
        "total_pending_udhaar": total_pending,
        "collected_today": collected_today,
        "collected_yesterday": collected_yesterday,
        "credit_issued_today": credit_issued_today,
        "active_credit_customers": active_credit,
        "customers": customers,
        "recent_transactions": [dict(t) for t in tx_rows],
    }