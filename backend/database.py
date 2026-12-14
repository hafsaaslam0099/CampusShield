"""
database.py - Optional REDACTED SQLite log.

Privacy: we only store the host name (e.g. evil-site.com), never the full
path or query string, because those can contain personal data or tokens.
"""
import sqlite3

from config import DB_PATH


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row      # rows behave like dictionaries
    return conn


def init_db():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS checks (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                checked_at   TEXT,
                source       TEXT,     -- popup / context-menu / portal / qr
                checked_by   TEXT,     -- name typed in the extension settings
                role         TEXT,     -- admin / student
                scheme       TEXT,
                host         TEXT,     -- REDACTED: host only, no path or query
                risk_label   TEXT,
                risk_score   INTEGER,
                was_shortened INTEGER
            )""")


def log_check(result, source, checked_by, role):
    with connect() as conn:
        conn.execute(
            "INSERT INTO checks (checked_at, source, checked_by, role, scheme, host, "
            "risk_label, risk_score, was_shortened) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (result["checked_at"], source, checked_by, role, result["scheme"], result["host"],
             result["risk_label"], result["risk_score"], int(result["shortener"]["is_shortener"])))


def recent_checks(limit=100):
    with connect() as conn:
        rows = conn.execute("SELECT * FROM checks ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(row) for row in rows]


def get_stats():
    with connect() as conn:
        rows = conn.execute("SELECT risk_label, COUNT(*) AS n FROM checks GROUP BY risk_label").fetchall()
    counts = {row["risk_label"]: row["n"] for row in rows}
    return {
        "total": sum(counts.values()),
        "Higher risk": counts.get("Higher risk", 0),
        "Needs review": counts.get("Needs review", 0),
        "Lower observed risk": counts.get("Lower observed risk", 0),
    }
