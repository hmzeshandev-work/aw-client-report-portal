"""SQLite layer. Schema + tiny helpers. Nothing fancy — 6 clients, 1 user."""
import sqlite3
import json
import os
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(os.environ.get("PORTAL_DB", "data/portal.db"))


def init():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with conn() as c:
        c.executescript(SCHEMA)


SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name1 TEXT NOT NULL,
    dob1 TEXT NOT NULL,
    ssn4_1 TEXT,
    name2 TEXT,
    dob2 TEXT,
    ssn4_2 TEXT,
    monthly_inflow REAL NOT NULL,         -- after-tax salary, household
    monthly_outflow REAL NOT NULL,        -- agreed expense budget
    insurance_deductibles REAL NOT NULL DEFAULT 0,
    trust_address TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    owner TEXT NOT NULL,                  -- 'client1' | 'client2' | 'joint'
    category TEXT NOT NULL,               -- 'retirement' | 'non_retirement' | 'liability'
    name TEXT NOT NULL,                   -- e.g. 'Roth IRA', 'Schwab Brokerage', 'Mortgage'
    last4 TEXT,
    interest_rate REAL,                   -- liabilities only
    sort_order INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    period_label TEXT NOT NULL,           -- e.g. 'Q2 2026'
    balances_json TEXT NOT NULL,          -- { account_id: balance, "private_reserve": x, "schwab_cash": y, "trust_value": z }
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


@contextmanager
def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    try:
        yield c
        c.commit()
    finally:
        c.close()


def get_client(client_id: int) -> dict | None:
    with conn() as c:
        row = c.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
        return dict(row) if row else None


def list_clients() -> list[dict]:
    with conn() as c:
        rows = c.execute(
            """
            SELECT clients.*, (
                SELECT created_at FROM reports
                WHERE reports.client_id = clients.id
                ORDER BY id DESC LIMIT 1
            ) AS last_report_at
            FROM clients ORDER BY name1
            """
        ).fetchall()
        return [dict(r) for r in rows]


def get_accounts(client_id: int) -> list[dict]:
    with conn() as c:
        rows = c.execute(
            "SELECT * FROM accounts WHERE client_id = ? ORDER BY category, owner, sort_order, id",
            (client_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def save_report(client_id: int, period_label: str, balances: dict) -> int:
    with conn() as c:
        cur = c.execute(
            "INSERT INTO reports (client_id, period_label, balances_json) VALUES (?, ?, ?)",
            (client_id, period_label, json.dumps(balances)),
        )
        return cur.lastrowid


def get_report(report_id: int) -> dict | None:
    with conn() as c:
        row = c.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
        if not row:
            return None
        r = dict(row)
        r["balances"] = json.loads(r["balances_json"])
        return r


def latest_balances(client_id: int) -> dict:
    """Return last submitted balances, for prefilling 'use last value' on the form."""
    with conn() as c:
        row = c.execute(
            "SELECT balances_json FROM reports WHERE client_id = ? ORDER BY id DESC LIMIT 1",
            (client_id,),
        ).fetchone()
        return json.loads(row["balances_json"]) if row else {}
