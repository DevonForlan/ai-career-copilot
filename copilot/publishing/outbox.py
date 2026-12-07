"""Outbox: the single path for actions that leave the machine as the user.

Guarantees:
- Only approved content can be enqueued (approval bound to text hash).
- One idempotency key per (post, approved text). Re-enqueueing is a no-op.
- A request whose outcome is unknown (timeout after send) is NEVER blindly retried — it goes to
  `needs_reconcile` and a human confirms on LinkedIn whether it was posted. The Posts API has no
  idempotency key and self-serve apps cannot list their own posts (r_member_social is restricted),
  so automatic reconciliation is not possible. See SECURITY_DESIGN.md §Reliability.
- 429/5xx → retry with exponential backoff + jitter, honouring Retry-After. Other 4xx → permanent failure.
"""
from __future__ import annotations

import json
import random
import sqlite3
from datetime import datetime, timedelta, timezone

from copilot.content import workflow
from copilot.publishing import linkedin

MAX_ATTEMPTS = 5
BASE_DELAY_S = 60
MAX_DELAY_S = 3600


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def backoff_seconds(attempt: int, retry_after: str | None = None, rng=random.random) -> int:
    if retry_after and str(retry_after).isdigit():
        return min(int(retry_after), MAX_DELAY_S)
    exp = min(MAX_DELAY_S, BASE_DELAY_S * 2 ** (attempt - 1))
    return int(exp / 2 + rng() * exp / 2)   # "equal jitter"


def enqueue_post(conn: sqlite3.Connection, post_id: int, author_urn: str, image_urn: str | None = None,
                 alt_text: str = "") -> int:
    post = workflow.get_post(conn, post_id)
    workflow.assert_approved(post)
    key = f"linkedin-post:{post_id}:{post['approved_hash']}"
    payload = {"post_id": post_id, "body": linkedin.build_post(author_urn, post["draft"], image_urn, alt_text)}
    conn.execute("INSERT OR IGNORE INTO outbox(idempotency_key, action, payload, next_attempt_at) VALUES (?,?,?,?)",
                 (key, "linkedin.post", json.dumps(payload), post["scheduled_for"] or _iso(_utcnow())))
    return conn.execute("SELECT id FROM outbox WHERE idempotency_key=?", (key,)).fetchone()[0]


def due(conn, now: datetime | None = None) -> list[sqlite3.Row]:
    now_s = _iso(now or _utcnow())
    return conn.execute("""SELECT * FROM outbox WHERE state IN ('pending','failed_retryable')
                           AND (next_attempt_at IS NULL OR next_attempt_at <= ?) ORDER BY id""", (now_s,)).fetchall()


def process(conn, item_id: int, transport, access_token: str, version: str, now: datetime | None = None) -> str:
    now = now or _utcnow()
    # Claim the item atomically: only one runner can move pending → in_flight.
    claimed = conn.execute("""UPDATE outbox SET state='in_flight', attempts=attempts+1,
                              updated_at=strftime('%Y-%m-%dT%H:%M:%SZ','now')
                              WHERE id=? AND state IN ('pending','failed_retryable')""", (item_id,)).rowcount
    if not claimed:
        return "skipped"
    item = conn.execute("SELECT * FROM outbox WHERE id=?", (item_id,)).fetchone()
    payload = json.loads(item["payload"])
    post = workflow.get_post(conn, payload["post_id"])
    try:
        workflow.assert_approved(post)          # re-check at send time: edits after enqueue block sending
    except workflow.TransitionError as e:
        _set(conn, item_id, "failed_permanent", last_error=str(e))
        return "failed_permanent"
    if post["state"] != "publishing":
        workflow.transition(conn, post["id"], "publishing", "system", f"outbox #{item_id}")
    try:
        resp = linkedin.create_post(transport, access_token, version, payload["body"])
    except linkedin.TransportTimeout as e:
        _set(conn, item_id, "needs_reconcile", last_error=f"outcome unknown: {e}")
        return "needs_reconcile"
    if resp.status == 201:
        urn = linkedin.post_urn_from(resp)
        _set(conn, item_id, "succeeded", external_id=urn)
        workflow.transition(conn, post["id"], "published", "system", urn or "")
        return "succeeded"
    retryable = resp.status == 429 or resp.status >= 500
    if retryable and item["attempts"] < MAX_ATTEMPTS:
        retry_after = {k.lower(): v for k, v in resp.headers.items()}.get("retry-after")
        nxt = now + timedelta(seconds=backoff_seconds(item["attempts"], retry_after))
        _set(conn, item_id, "failed_retryable", last_error=f"HTTP {resp.status}", next_attempt_at=_iso(nxt))
        workflow.transition(conn, post["id"], "scheduled", "system", f"retry at {_iso(nxt)}")
        return "failed_retryable"
    _set(conn, item_id, "failed_permanent", last_error=f"HTTP {resp.status}: {resp.body[:300]!r}")
    workflow.transition(conn, post["id"], "failed", "system", f"HTTP {resp.status}")
    return "failed_permanent"


def resolve_reconcile(conn, item_id: int, was_published: bool, external_id: str | None = None) -> None:
    """Human answers 'did it appear on my profile?' after checking LinkedIn."""
    item = conn.execute("SELECT * FROM outbox WHERE id=?", (item_id,)).fetchone()
    assert item["state"] == "needs_reconcile"
    post_id = json.loads(item["payload"])["post_id"]
    if was_published:
        _set(conn, item_id, "succeeded", external_id=external_id)
        workflow.transition(conn, post_id, "published", "human", "confirmed after reconcile")
    else:
        _set(conn, item_id, "failed_retryable", next_attempt_at=_iso(_utcnow()), last_error="human: not posted")
        workflow.transition(conn, post_id, "scheduled", "human", "retry after reconcile")


def _set(conn, item_id, state, **cols):
    cols["state"] = state
    sets = ", ".join(f"{k}=?" for k in cols)
    conn.execute(f"UPDATE outbox SET {sets}, updated_at=strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE id=?",
                 (*cols.values(), item_id))
