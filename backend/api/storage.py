"""Saved programs. SQLite (stdlib) keeps the project runnable with zero setup;
swap this module for SQLAlchemy/PostgreSQL if user accounts are needed (see docs/er_diagram)."""
import os
import sqlite3
import threading
from datetime import datetime, timezone
from typing import List, Optional

DB_PATH = os.environ.get("MINILANG_DB", os.path.join(os.path.dirname(__file__), "..", "data", "minilang.db"))
_lock = threading.Lock()


def _conn():
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS programs (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE,
        source TEXT NOT NULL, updated_at TEXT NOT NULL)""")
    return c


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def list_programs() -> List[dict]:
    with _lock, _conn() as c:
        return [dict(r) for r in c.execute("SELECT id, name, updated_at FROM programs ORDER BY updated_at DESC")]


def get_program(pid: int) -> Optional[dict]:
    with _lock, _conn() as c:
        r = c.execute("SELECT * FROM programs WHERE id = ?", (pid,)).fetchone()
        return dict(r) if r else None


def save_program(name: str, source: str) -> dict:
    """Create, or overwrite when the name already exists."""
    with _lock, _conn() as c:
        c.execute("""INSERT INTO programs (name, source, updated_at) VALUES (?, ?, ?)
                     ON CONFLICT(name) DO UPDATE SET source = excluded.source, updated_at = excluded.updated_at""",
                  (name, source, _now()))
        return dict(c.execute("SELECT * FROM programs WHERE name = ?", (name,)).fetchone())


def update_program(pid: int, name: str, source: str) -> Optional[dict]:
    with _lock, _conn() as c:
        cur = c.execute("UPDATE programs SET name = ?, source = ?, updated_at = ? WHERE id = ?", (name, source, _now(), pid))
        if cur.rowcount == 0:
            return None
        return dict(c.execute("SELECT * FROM programs WHERE id = ?", (pid,)).fetchone())


def delete_program(pid: int) -> bool:
    with _lock, _conn() as c:
        return c.execute("DELETE FROM programs WHERE id = ?", (pid,)).rowcount > 0
