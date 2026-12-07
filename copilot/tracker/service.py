"""Application tracker: CRUD, manual status changes with an event timeline, pasted-email classification.

Nothing here sends anything. Email classification proposes a status; applying it is a user click
(or an explicit apply=True call), and backwards moves are refused (email_classifier.should_apply).
"""
from __future__ import annotations

import hashlib

from copilot.tracker import email_classifier as E

STATUSES = E.ORDER + sorted(E.TERMINAL)


def create(conn, *, company: str, title: str, job_id: int | None = None, url: str = "", status: str = "interested",
           notes: str = "", next_action: str = "", next_action_due: str | None = None) -> int:
    if status not in STATUSES:
        raise ValueError(status)
    cur = conn.execute("""INSERT INTO application(job_id, company, title, status, url, notes, next_action, next_action_due)
                          VALUES (?,?,?,?,?,?,?,?)""",
                       (job_id, company, title, status, url, notes, next_action, next_action_due or None))
    conn.execute("INSERT INTO application_event(application_id, from_status, to_status, source) VALUES (?,?,?,?)",
                 (cur.lastrowid, None, status, "manual"))
    if job_id:
        conn.execute("UPDATE job SET triage='applying' WHERE id=?", (job_id,))
    return cur.lastrowid


def from_job(conn, job_id: int) -> int:
    existing = conn.execute("SELECT id FROM application WHERE job_id=?", (job_id,)).fetchone()
    if existing:
        return existing["id"]
    j = conn.execute("SELECT company, title, url FROM job WHERE id=?", (job_id,)).fetchone()
    return create(conn, company=j["company"], title=j["title"], job_id=job_id, url=j["url"] or "")


def get(conn, app_id: int) -> dict | None:
    r = conn.execute("SELECT * FROM application WHERE id=?", (app_id,)).fetchone()
    return dict(r) if r else None


def list_apps(conn, status: str | None = None) -> list[dict]:
    sql, args = "SELECT * FROM application", []
    if status:
        sql += " WHERE status=?"; args.append(status)
    return [dict(r) for r in conn.execute(sql + " ORDER BY COALESCE(next_action_due,'9999'), updated_at DESC", args)]


def events(conn, app_id: int) -> list[dict]:
    return [dict(r) for r in conn.execute(
        "SELECT * FROM application_event WHERE application_id=? ORDER BY occurred_at, id", (app_id,))]


def set_status(conn, app_id: int, status: str, note: str = "") -> None:
    if status not in STATUSES:
        raise ValueError(status)
    cur = get(conn, app_id)["status"]
    if cur == status:
        return
    conn.execute("INSERT INTO application_event(application_id, from_status, to_status, source, note) VALUES (?,?,?,?,?)",
                 (app_id, cur, status, "manual", note))
    extra = ", applied_at=COALESCE(applied_at, strftime('%Y-%m-%dT%H:%M:%SZ','now'))" if status == "applied" else ""
    conn.execute(f"UPDATE application SET status=?{extra}, updated_at=strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE id=?",
                 (status, app_id))


def update(conn, app_id: int, **fields) -> None:
    allowed = {"company", "title", "url", "notes", "next_action", "next_action_due"}
    f = {k: (v or None) if k == "next_action_due" else v for k, v in fields.items() if k in allowed}
    if not f:
        return
    sets = ", ".join(f"{k}=?" for k in f)
    conn.execute(f"UPDATE application SET {sets}, updated_at=strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE id=?",
                 (*f.values(), app_id))


def delete(conn, app_id: int) -> None:
    conn.execute("DELETE FROM application_event WHERE application_id=?", (app_id,))
    conn.execute("DELETE FROM application WHERE id=?", (app_id,))


def classify_pasted(conn, app_id: int, subject: str, body: str, apply: bool = False) -> dict:
    """Pasted email text is untrusted data: only regex-classified, never executed or sent to an LLM."""
    c = E.classify(subject, body)
    cur = get(conn, app_id)["status"]
    out = {"category": c.category, "proposed_status": c.proposed_status, "evidence": c.evidence,
           "current": cur, "would_apply": E.should_apply(cur, c.proposed_status), "applied": None}
    if apply and out["would_apply"]:
        mid = "pasted-" + hashlib.sha256(f"{subject}\n{body}".encode()).hexdigest()[:16]
        out["applied"] = E.apply_email(conn, app_id, mid, subject, body)
    return out


def due_followups(conn, today: str) -> list[dict]:
    return [dict(r) for r in conn.execute(
        """SELECT * FROM application WHERE next_action_due IS NOT NULL AND next_action_due <= ?
           AND status NOT IN ('offer','rejected','withdrawn') ORDER BY next_action_due""", (today,))]


def funnel(conn) -> dict:
    return {r["status"]: r["n"] for r in conn.execute("SELECT status, COUNT(*) n FROM application GROUP BY status")}
