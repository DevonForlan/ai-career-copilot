"""SQLite access: stdlib sqlite3 + hand-written SQL (no ORM, see DECISION_LOG D-003)."""
from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def connect(path: str | Path = ":memory:") -> sqlite3.Connection:
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, isolation_level=None)  # autocommit; use explicit BEGIN for multi-statement units
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    return conn


def backup(conn: sqlite3.Connection, dest: str | Path) -> None:
    """Online, consistent backup (sqlite3 backup API) — safe while the app is running."""
    Path(dest).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(dest) as target:
        conn.backup(target)
