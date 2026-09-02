"""
database.py
Handles all SQLite operations for the Intelligent RPA System:
- Schema creation (jobs + users)
- User registration / login lookups
- Logging job runs (status, execution time, audit details) per user
- Fetching job history
- Computing dashboard metrics
"""

import sqlite3
from datetime import datetime
from contextlib import contextmanager
import pandas as pd

DB_PATH = "rpa_system.db"


@contextmanager
def get_connection():
    """Context-managed SQLite connection with row factory for dict-like access."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    """Create the jobs and users tables if they don't already exist, and
    migrate older databases that predate the users/username columns."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_name TEXT NOT NULL,
                task_type TEXT NOT NULL,
                status TEXT NOT NULL,               -- 'Success' or 'Failed'
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                execution_time REAL NOT NULL,        -- seconds
                input_rows INTEGER,
                output_rows INTEGER,
                details TEXT,                         -- audit log / summary text
                username TEXT
            )
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

        # Migration safety net: older DBs created before the username
        # column existed won't have it. Add it quietly if missing.
        existing_cols = [row["name"] for row in conn.execute("PRAGMA table_info(jobs)")]
        if "username" not in existing_cols:
            conn.execute("ALTER TABLE jobs ADD COLUMN username TEXT")


# ---------------------------------------------------------------------------
# User accounts
# ---------------------------------------------------------------------------
def username_exists(username):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT 1 FROM users WHERE username = ?", (username,)
        ).fetchone()
    return row is not None


def create_user(username, password_hash, salt):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO users (username, password_hash, salt, created_at) VALUES (?, ?, ?, ?)",
            (username, password_hash, salt, now_str()),
        )


def get_user(username):
    """Return the user row (as a dict) for the given username, or None."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
    return dict(row) if row else None


# ---------------------------------------------------------------------------
# Jobs
# ---------------------------------------------------------------------------
def log_job(task_name, task_type, status, start_time, end_time,
            execution_time, input_rows=None, output_rows=None, details="",
            username=None):
    """Insert a completed job run into the audit log, tagged to a user."""
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO jobs (task_name, task_type, status, start_time, end_time,
                               execution_time, input_rows, output_rows, details, username)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (task_name, task_type, status, start_time, end_time,
             execution_time, input_rows, output_rows, details, username),
        )


def get_all_jobs(username=None):
    """
    Return job records as a pandas DataFrame, most recent first.
    If username is given, only that user's jobs are returned.
    """
    with get_connection() as conn:
        if username:
            df = pd.read_sql_query(
                "SELECT * FROM jobs WHERE username = ? ORDER BY id DESC",
                conn, params=(username,),
            )
        else:
            df = pd.read_sql_query("SELECT * FROM jobs ORDER BY id DESC", conn)
    return df


def get_metrics(username=None):
    """Return summary metrics used by the dashboard, optionally scoped to a user."""
    with get_connection() as conn:
        if username:
            total = conn.execute(
                "SELECT COUNT(*) FROM jobs WHERE username = ?", (username,)
            ).fetchone()[0]
            success = conn.execute(
                "SELECT COUNT(*) FROM jobs WHERE status = 'Success' AND username = ?",
                (username,),
            ).fetchone()[0]
            failed = conn.execute(
                "SELECT COUNT(*) FROM jobs WHERE status = 'Failed' AND username = ?",
                (username,),
            ).fetchone()[0]
            avg_time = conn.execute(
                "SELECT AVG(execution_time) FROM jobs WHERE username = ?", (username,)
            ).fetchone()[0]
        else:
            total = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
            success = conn.execute(
                "SELECT COUNT(*) FROM jobs WHERE status = 'Success'"
            ).fetchone()[0]
            failed = conn.execute(
                "SELECT COUNT(*) FROM jobs WHERE status = 'Failed'"
            ).fetchone()[0]
            avg_time = conn.execute(
                "SELECT AVG(execution_time) FROM jobs"
            ).fetchone()[0]

    success_rate = round((success / total) * 100, 2) if total > 0 else 0.0
    avg_time = round(avg_time, 3) if avg_time else 0.0

    return {
        "total_jobs": total,
        "successful_jobs": success,
        "failed_jobs": failed,
        "success_rate": success_rate,
        "avg_execution_time": avg_time,
    }


def clear_all_jobs(username=None):
    """Delete job history. If username is given, only that user's jobs are cleared."""
    with get_connection() as conn:
        if username:
            conn.execute("DELETE FROM jobs WHERE username = ?", (username,))
        else:
            conn.execute("DELETE FROM jobs")


def now_str():
    """Helper: current timestamp as a readable string."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

