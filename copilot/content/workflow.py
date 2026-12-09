"""Post workflow: an explicit state machine persisted in SQLite (DECISION_LOG D-004).

idea → researching → brief_ready → drafting → in_review → approved → scheduled → publishing → published
                                       ↑            │
                                       └ changes_requested ┘
Approval is a human-only transition and is bound to the sha256 of the exact text approved:
editing the draft afterwards silently invalidates the approval.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3

TRANSITIONS = {
    "idea": {"researching", "archived"},
    "researching": {"brief_ready", "failed"},
    "brief_ready": {"drafting", "archived"},
    "drafting": {"in_review", "failed"},
    "in_review": {"approved", "changes_requested", "archived"},
    "changes_requested": {"drafting", "archived"},
    "approved": {"scheduled", "publishing", "drafting"},
    "scheduled": {"publishing", "approved"},
    "publishing": {"published", "failed", "scheduled"},
    "failed": {"drafting", "scheduled", "archived"},
    "published": {"archived"},
    "archived": set(),
}
HUMAN_ONLY = {"approved"}


class TransitionError(Exception):
    pass


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def create_post(conn: sqlite3.Connection, topic: str, pillar: str = "", post_type: str = "") -> int:
    cur = conn.execute("INSERT INTO post(topic, pillar, post_type) VALUES (?,?,?)", (topic, pillar, post_type))
    _event(conn, cur.lastrowid, None, "idea", "human", "created")
    return cur.lastrowid


def get_post(conn, post_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM post WHERE id=?", (post_id,)).fetchone()
    if row is None:
        raise KeyError(post_id)
    return row


def transition(conn, post_id: int, to: str, actor: str, detail: str = "", **fields) -> None:
    post = get_post(conn, post_id)
    frm = post["state"]
    if to not in TRANSITIONS[frm]:
        raise TransitionError(f"{frm} → {to} not allowed")
    if to in HUMAN_ONLY and actor != "human":
        raise TransitionError(f"{to} requires a human actor")
    if to == "approved":
        fields["approved_at"] = _now(conn)
        fields["approved_hash"] = text_hash(post["draft"] or "")
    if to in ("drafting", "changes_requested"):
        fields.setdefault("approved_at", None)
        fields.setdefault("approved_hash", None)
    if to in ("scheduled", "publishing"):
        assert_approved(post)
    sets = ", ".join(f"{k}=?" for k in fields) + (", " if fields else "")
    conn.execute(f"UPDATE post SET {sets}state=?, updated_at=strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE id=?",
                 (*fields.values(), to, post_id))
    _event(conn, post_id, frm, to, actor, detail)


def update_draft(conn, post_id: int, draft: str) -> None:
    """Editing text never preserves approval: approved/scheduled posts fall back to drafting."""
    post = get_post(conn, post_id)
    if post["state"] in ("approved", "scheduled"):
        if post["state"] == "scheduled":
            transition(conn, post_id, "approved", "human", "edit unschedules")  # human edited it
        transition(conn, post_id, "drafting", "system", "draft edited after approval")
    if post["draft"] and post["draft"] != draft:          # keep the previous text: last 20 versions in extras
        import json as _json
        from datetime import datetime as _dt
        ex = _json.loads(post["extras"] or "{}") if "extras" in post.keys() else {}
        vs = ex.get("versions", [])
        vs.append({"at": _dt.now().isoformat(timespec="seconds"), "sha": text_hash(post["draft"])[:12],
                   "chars": len(post["draft"]), "state": post["state"], "text": post["draft"]})
        ex["versions"] = vs[-20:]
        conn.execute("UPDATE post SET extras=? WHERE id=?", (_json.dumps(ex, ensure_ascii=False), post_id))
    conn.execute("UPDATE post SET draft=?, updated_at=strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE id=?", (draft, post_id))


def assert_approved(post: sqlite3.Row) -> None:
    if not post["approved_at"] or post["approved_hash"] != text_hash(post["draft"] or ""):
        raise TransitionError("post is not approved in its current form")


def history(conn, post_id: int) -> list[tuple]:
    return [tuple(r) for r in conn.execute(
        "SELECT from_state, to_state, actor FROM workflow_event WHERE entity=? ORDER BY id", (f"post:{post_id}",))]


def _event(conn, post_id, frm, to, actor, detail):
    conn.execute("INSERT INTO workflow_event(entity, from_state, to_state, actor, detail) VALUES (?,?,?,?,?)",
                 (f"post:{post_id}", frm, to, actor, detail))


def _now(conn) -> str:
    return conn.execute("SELECT strftime('%Y-%m-%dT%H:%M:%SZ','now')").fetchone()[0]


def save_json(conn, post_id: int, column: str, obj) -> None:
    assert column in ("brief", "review", "extras")      # column names are never user input
    conn.execute(f"UPDATE post SET {column}=? WHERE id=?", (json.dumps(obj, ensure_ascii=False), post_id))
