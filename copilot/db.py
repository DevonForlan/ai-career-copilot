"""SQLite access: stdlib sqlite3 + hand-written SQL (no ORM, DECISION_LOG D-003).

Schema changes are numbered SQL files in copilot/migrations/, applied once each and recorded in
`schema_migrations`. Never edit an applied migration — add a new one.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).with_name("migrations")
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "data" / "copilot.db"


def connect(path: str | Path = ":memory:", migrate_db: bool = True) -> sqlite3.Connection:
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if str(path) != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA busy_timeout = 30000")
    if migrate_db:
        migrate(conn)
    return conn


def migrate(conn: sqlite3.Connection) -> list[str]:
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY, "
                 "applied_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')))")
    done = {r[0] for r in conn.execute("SELECT name FROM schema_migrations")}
    applied = []
    for f in sorted(MIGRATIONS_DIR.glob("*.sql")):
        if f.name in done:
            continue
        sql = f.read_text(encoding="utf-8")
        conn.execute("BEGIN")
        try:
            # executescript would COMMIT implicitly; run statements one by one inside our transaction.
            for stmt in _split(sql):
                conn.execute(stmt)
            conn.execute("INSERT INTO schema_migrations(name) VALUES (?)", (f.name,))
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
        applied.append(f.name)
    return applied


def _split(sql: str) -> list[str]:
    """Split a script into statements using sqlite3.complete_statement (handles quotes and comments)."""
    out, buf = [], ""
    for line in sql.splitlines(keepends=True):
        buf += line
        if sqlite3.complete_statement(buf):
            stmt = buf.strip()
            buf = ""
            body = "\n".join(l for l in stmt.splitlines() if not l.strip().startswith("--")).strip()
            if body and not body.upper().startswith("PRAGMA"):
                out.append(stmt)
    if buf.strip() and "\n".join(l for l in buf.splitlines() if not l.strip().startswith("--")).strip():
        raise ValueError("incomplete SQL statement at end of migration")
    return out


def backup(conn: sqlite3.Connection, dest: str | Path) -> Path:
    """Online, consistent backup (sqlite3 backup API) — safe while the app is running."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    target = sqlite3.connect(str(dest))
    try:
        conn.backup(target)
    finally:
        target.close()
    return dest


def restore(backup_file: str | Path, dest: str | Path) -> dict:
    """Copy a backup into `dest` and verify integrity + per-table row counts."""
    src = sqlite3.connect(str(backup_file))
    try:
        check = src.execute("PRAGMA integrity_check").fetchone()[0]
        if check != "ok":
            raise RuntimeError(f"backup failed integrity_check: {check}")
        tables = [r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        counts = {t: src.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tables}
        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        target = sqlite3.connect(str(dest))
        try:
            src.backup(target)
        finally:
            target.close()
    finally:
        src.close()
    return {"integrity": check, "counts": counts}


def prune_backups(folder: str | Path, keep: int = 30) -> list[Path]:
    files = sorted(Path(folder).glob("copilot-*.db"))
    removed = files[:-keep] if len(files) > keep else []
    for f in removed:
        f.unlink()
    return removed
