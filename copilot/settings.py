"""Non-secret settings stored as JSON in the `setting` table, with explicit defaults.

Anything the user has not confirmed stays at an explicit "unset" value — never a guessed default
(e.g. LinkedIn plan is "unset", not "Premium Career").
"""
from __future__ import annotations

import copy
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / "private"

DEFAULTS: dict = {
    "preferences": {
        "target_countries": ["Singapore", "Japan", "Netherlands", "Germany", "United Kingdom", "Ireland",
                             "Canada", "Australia", "Taiwan"],
        "remote_ok": True,
        "remote_regions": ["APAC", "Asia", "Taiwan", "Anywhere", "Worldwide", "Global"],
        "remote_from_home_country_ok": True,
        "home_country": "Taiwan",
        "needs_sponsorship": True,
        "strict_location": True,
        "target_titles": ["Data Engineer", "Database Engineer", "Database Reliability Engineer", "MongoDB",
                          "DBA", "Database Administrator", "Technical Support Engineer", "Support Engineer",
                          "Solutions Engineer", "Solutions Architect", "Customer Success Engineer",
                          "Technical Account Manager", "AI Engineer", "Generative AI Engineer"],
        "exclude_title_keywords": ["intern", "internship", "director", "vice president", "vp ", "head of",
                                   "recruiter", "sales development", "account executive", "data scientist", "data science",
                                   "researcher", "frontend", "front-end", "ios", "android"],
        "salary_floor": None,
        "salary_currency": None,
        "blocked_companies": [],
        "min_score_dashboard": 65,
        "_confirmed": False,          # becomes True when the user saves the form
    },
    "profile": {"total_years": None, "years_evidence": None},
    "providers": {"llm": "mock", "llm_model": "claude-opus-5-5", "ollama_url": "http://localhost:11434",
                  "ollama_model": "", "search": "none", "claude_cli_model": "", "per_call_usd": 0.5,
                  "monthly_usd_cap": 5.0},
    # Content feeds for topic discovery (public RSS/Atom only).
    "feeds": {"urls": ["https://www.mongodb.com/blog/rss", "https://aws.amazon.com/blogs/database/feed/"]},
    # Daily background run (copilot.ops.runner). daily_drafts > 0 generates that many review drafts per day via the
    # public-data content provider (budget-capped); 0 = off. Nothing is ever published automatically.
    "ops": {"daily_drafts": 0},
    "linkedin": {"plan": "unset", "publish_mode": "click", "api_version": "202611",
                 "redirect_uri": "http://127.0.0.1:8000/auth/linkedin/callback"},
    "budget": {"option": "unset"},
    # Contact line printed on generated resumes. Stored locally only; never sent to an LLM.
    "resume_header": {"name": "", "location": "", "email": "", "linkedin": "", "github": ""},
}


def get(conn: sqlite3.Connection, key: str):
    row = conn.execute("SELECT value FROM setting WHERE key=?", (key,)).fetchone()
    base = copy.deepcopy(DEFAULTS.get(key))
    if row is None:
        return base
    val = json.loads(row["value"])
    if isinstance(base, dict) and isinstance(val, dict):
        base.update(val)
        return base
    return val


def put(conn: sqlite3.Connection, key: str, value) -> None:
    conn.execute("""INSERT INTO setting(key, value) VALUES (?,?)
                    ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=strftime('%Y-%m-%dT%H:%M:%SZ','now')""",
                 (key, json.dumps(value, ensure_ascii=False)))


def update(conn: sqlite3.Connection, key: str, **changes) -> dict:
    cur = get(conn, key)
    cur.update(changes)
    put(conn, key, cur)
    return cur


# ---- denylist (private/, never committed) ----

def denylist_path() -> Path:
    return PRIVATE / "denylist.txt"


def load_denylist(path: Path | None = None) -> list[str]:
    p = path or denylist_path()
    if not p.exists():
        return []
    return [l.strip() for l in p.read_text(encoding="utf-8").splitlines() if l.strip() and not l.strip().startswith("#")]


def save_denylist(terms: list[str], path: Path | None = None) -> None:
    p = path or denylist_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("# One confidential term per line (customer names, project codes, internal hostnames).\n"
                 "# This file is git-ignored and never sent anywhere.\n" + "\n".join(t.strip() for t in terms if t.strip()) + "\n",
                 encoding="utf-8")
