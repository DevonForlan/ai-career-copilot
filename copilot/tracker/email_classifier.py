"""Classify job-search emails and propose application status changes.

Rules-first and conservative: a classification only PROPOSES a status change with the matching
phrase as evidence. Status changes are idempotent per message-id (application_event.dedup_key),
so re-syncing the mailbox never duplicates events. Email bodies are untrusted input.
Real Gmail access (gmail.readonly) is Phase 5 — see RESUME_GENERATION_RESEARCH.md §Gmail.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

RULES: list[tuple[str, str, re.Pattern[str]]] = [
    # (category, proposed_status, pattern) — order matters: rejection before generic "application"
    ("rejection", "rejected", re.compile(
        r"(?:unfortunately|regret to inform|not (?:be )?(?:moving|proceeding) forward|decided (?:not )?to (?:move|proceed) with other|"
        r"position has been filled|will not be progressing|not selected)", re.I)),
    ("offer", "offer", re.compile(r"(?:pleased to (?:extend|offer)|offer letter|job offer)", re.I)),
    ("interview_invite", "interviewing", re.compile(
        r"(?:schedule (?:an? |your )?(?:interview|call|chat)|invite you to (?:an? )?interview|interview (?:invitation|availability)|"
        r"book a time|calendly\.com|availability for (?:a|an) (?:call|interview)|next step(?:s)? (?:is|will be) (?:a|an) (?:interview|technical))", re.I)),
    ("recruiter_reply", "recruiter_replied", re.compile(
        r"(?:came across your profile|your background|would love to (?:chat|connect)|thanks for (?:reaching out|your message))", re.I)),
    ("application_confirmation", "applied", re.compile(
        r"(?:thank you for (?:your )?appl(?:ying|ication)|we(?:'ve| have) received your application|application (?:has been )?received)", re.I)),
]

ORDER = ["discovered", "interested", "shortlisted", "preparing", "applied", "recruiter_replied", "screening",
         "interviewing", "technical_interview", "final_interview", "offer"]
TERMINAL = {"offer", "rejected", "withdrawn"}


@dataclass
class EmailClass:
    category: str
    proposed_status: str | None
    evidence: str | None


def classify(subject: str, body: str) -> EmailClass:
    text = f"{subject}\n{body}"
    for cat, status, rx in RULES:
        m = rx.search(text)
        if m:
            s = max(0, m.start() - 60)
            return EmailClass(cat, status, text[s:m.end() + 60].replace("\n", " ").strip())
    return EmailClass("other", None, None)


def should_apply(current: str, proposed: str | None) -> bool:
    """Never move backwards (e.g. a late 'application received' after an interview invite)."""
    if proposed is None or current in TERMINAL:
        return False
    if proposed in ("rejected", "withdrawn"):
        return True
    return proposed in ORDER and current in ORDER and ORDER.index(proposed) > ORDER.index(current)


def apply_email(conn, application_id: int, message_id: str, subject: str, body: str) -> str | None:
    c = classify(subject, body)
    cur = conn.execute("SELECT status FROM application WHERE id=?", (application_id,)).fetchone()["status"]
    if not should_apply(cur, c.proposed_status):
        return None
    inserted = conn.execute(
        "INSERT OR IGNORE INTO application_event(application_id, from_status, to_status, source, dedup_key, note) "
        "VALUES (?,?,?,?,?,?)",
        (application_id, cur, c.proposed_status, f"email:{message_id}", f"email:{message_id}", c.evidence)).rowcount
    if inserted:
        conn.execute("UPDATE application SET status=?, updated_at=strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE id=?",
                     (c.proposed_status, application_id))
        return c.proposed_status
    return None
