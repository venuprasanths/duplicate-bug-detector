"""SQLite database layer: tables, seed data and small query helpers."""

import os
import sqlite3
from datetime import datetime

DB_PATH = os.environ.get(
    "DB_PATH",
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bugs.db"),
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS bugs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    description TEXT NOT NULL,
    module      TEXT NOT NULL DEFAULT 'Other',
    severity    TEXT NOT NULL DEFAULT 'Medium',
    status      TEXT NOT NULL DEFAULT 'Open',
    reporter    TEXT DEFAULT '',
    group_id    INTEGER NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS similarities (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    bug_id         INTEGER NOT NULL,
    similar_bug_id INTEGER NOT NULL,
    score          REAL NOT NULL
);
"""

# Sample reports so the dashboard and duplicate groups are visible
# immediately during the demo. Bugs 1-2 and 3-4 are duplicate pairs.
SEED_BUGS = [
    ("Login button not working",
     "Clicking the login button does nothing. The login page does not respond after entering username and password.",
     "Login", "High", "Open", "Arun", 1),
    ("Unable to sign in, button not responding",
     "I cannot login. The login button is not responding when I click it after typing my password.",
     "Login", "High", "Duplicate", "Priya", 1),
    ("Payment page crashes on checkout",
     "The app crashes when I try to pay. Payment fails and the checkout screen closes suddenly.",
     "Payment", "Critical", "Open", "Kavin", 2),
    ("App crashes during payment",
     "During checkout payment the application crashes and closes. Paying is not working.",
     "Payment", "Critical", "Duplicate", "Divya", 2),
    ("Dashboard charts load very slowly",
     "Dashboard graphs take more than 20 seconds to load. The dashboard is very slow every morning.",
     "Dashboard", "Medium", "Open", "Arun", 3),
    ("Profile picture upload fails",
     "Uploading a profile picture fails with an error. Image upload is not working in profile settings.",
     "Profile", "Low", "Open", "Priya", 4),
    ("Search results show wrong items",
     "Searching for a product shows unrelated wrong items in the search results list.",
     "Search", "Medium", "Open", "Kavin", 5),
]


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_connection()
    conn.executescript(SCHEMA)
    count = conn.execute("SELECT COUNT(*) FROM bugs").fetchone()[0]
    if count == 0:
        seed(conn)
    conn.commit()
    conn.close()


def seed(conn: sqlite3.Connection) -> None:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn.executemany(
        "INSERT INTO bugs (title, description, module, severity, status, reporter, group_id, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [(*bug, now) for bug in SEED_BUGS],
    )


def reset_db() -> None:
    conn = get_connection()
    conn.execute("DELETE FROM similarities")
    conn.execute("DELETE FROM bugs")
    conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('bugs', 'similarities')")
    seed(conn)
    conn.commit()
    conn.close()


def row_to_dict(row: sqlite3.Row) -> dict:
    return dict(row)
