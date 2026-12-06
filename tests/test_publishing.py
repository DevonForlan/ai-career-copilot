from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

import pytest

from copilot.content import workflow as W
from copilot.publishing import linkedin as L
from copilot.publishing import outbox as O

AUTHOR = "urn:li:person:abc123"
VER = "202611"


def _approved_post(conn, text="Hello (world) — test post #MongoDB"):
    pid = W.create_post(conn, "t")
    for s in ("researching", "brief_ready", "drafting"):
        W.transition(conn, pid, s, "system")
    W.update_draft(conn, pid, text)
    W.transition(conn, pid, "in_review", "system")
    W.transition(conn, pid, "approved", "human")
    return pid


def test_oauth_url_and_state():
    url, state = L.authorization_url("cid", "http://localhost:8000/cb")
    q = parse_qs(urlparse(url).query)
    assert q["scope"] == ["openid profile w_member_social"] and q["state"] == [state] and len(state) >= 24


def test_token_and_userinfo_mock():
    t = L.MockTransport([L.HttpResponse(200, {}, b'{"access_token":"tok","expires_in":5184000}'),
                         L.HttpResponse(200, {}, b'{"sub":"abc123","name":"Test"}')])
    tok = L.exchange_code(t, "code", "cid", "secret", "http://localhost/cb")
    assert tok["expires_in"] == 5184000
    assert L.member_urn(t, tok["access_token"]) == AUTHOR


def test_post_body_and_headers():
    body = L.build_post(AUTHOR, "Use (upserts) for [idempotency] #MongoDB")
    assert body["commentary"] == r"Use \(upserts\) for \[idempotency\] #MongoDB"
    assert body["lifecycleState"] == "PUBLISHED" and body["visibility"] == "PUBLIC"
    h = L.rest_headers("tok", VER)
    assert h["LinkedIn-Version"] == VER and h["X-Restli-Protocol-Version"] == "2.0.0"


def test_unapproved_post_cannot_be_enqueued(conn):
    pid = W.create_post(conn, "t")
    with pytest.raises(W.TransitionError):
        O.enqueue_post(conn, pid, AUTHOR)


def test_enqueue_is_idempotent_and_publish_succeeds(conn):
    pid = _approved_post(conn)
    a, b = O.enqueue_post(conn, pid, AUTHOR), O.enqueue_post(conn, pid, AUTHOR)
    assert a == b and conn.execute("SELECT COUNT(*) FROM outbox").fetchone()[0] == 1
    t = L.MockTransport([L.HttpResponse(201, {"x-restli-id": "urn:li:share:777"})])
    assert O.process(conn, a, t, "tok", VER) == "succeeded"
    assert O.process(conn, a, t, "tok", VER) == "skipped"         # second run never re-posts
    assert len(t.requests) == 1
    assert W.get_post(conn, pid)["state"] == "published"
    assert conn.execute("SELECT external_id FROM outbox").fetchone()[0] == "urn:li:share:777"


def test_429_backoff_then_success(conn):
    pid = _approved_post(conn)
    oid = O.enqueue_post(conn, pid, AUTHOR)
    t = L.MockTransport([L.HttpResponse(429, {"Retry-After": "120"}), L.HttpResponse(201, {"x-restli-id": "urn:li:share:9"})])
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    assert O.process(conn, oid, t, "tok", VER, now=now) == "failed_retryable"
    assert O.due(conn, now) == []                                   # not due before Retry-After
    later = now + timedelta(seconds=121)
    assert [r["id"] for r in O.due(conn, later)] == [oid]
    assert O.process(conn, oid, t, "tok", VER, now=later) == "succeeded"


def test_timeout_goes_to_reconcile_not_retry(conn):
    pid = _approved_post(conn)
    oid = O.enqueue_post(conn, pid, AUTHOR)
    t = L.MockTransport([L.TransportTimeout("read timed out")])
    assert O.process(conn, oid, t, "tok", VER) == "needs_reconcile"
    assert O.due(conn, datetime(2030, 1, 1, tzinfo=timezone.utc)) == []   # never auto-retried
    O.resolve_reconcile(conn, oid, was_published=True, external_id="urn:li:share:found")
    assert W.get_post(conn, pid)["state"] == "published"


def test_permanent_4xx(conn):
    pid = _approved_post(conn)
    oid = O.enqueue_post(conn, pid, AUTHOR)
    t = L.MockTransport([L.HttpResponse(422, {}, b'{"message":"bad"}')])
    assert O.process(conn, oid, t, "tok", VER) == "failed_permanent"
    assert W.get_post(conn, pid)["state"] == "failed"


def test_edit_after_enqueue_blocks_send(conn):
    pid = _approved_post(conn)
    oid = O.enqueue_post(conn, pid, AUTHOR)
    W.update_draft(conn, pid, "sneaky edit")
    t = L.MockTransport()
    assert O.process(conn, oid, t, "tok", VER) == "failed_permanent"
    assert t.requests == []


def test_backoff_bounds():
    assert O.backoff_seconds(1, rng=lambda: 0) == 30 and O.backoff_seconds(1, rng=lambda: 1) == 60
    assert O.backoff_seconds(20, rng=lambda: 1) == O.MAX_DELAY_S
    assert O.backoff_seconds(3, retry_after="7") == 7
