"""Publishing orchestration (DECISION_LOG D-010, D-023).

Modes:
  * Assisted (default, always available): copy the approved text into LinkedIn's own composer and post
    or schedule there (LinkedIn's native scheduler: 10 minutes – 3 months ahead). No API, no token.
  * Dry run (mock): shows the exact Posts API request that WOULD be sent. Never marks anything published.
  * Live click-to-publish: only with a real OAuth token (w_member_social), an approved post whose text
    hash still matches, and a human click that re-types the confirmation code. Never automatic —
    LinkedIn API Terms §3.1(26) prohibit automating posting, so there is no API scheduler.
"""
from __future__ import annotations

import json
from pathlib import Path
import secrets as pysecrets
from datetime import datetime, timedelta, timezone

from copilot import secrets, settings as S
from copilot.content import workflow as W
from copilot.publishing import linkedin as L
from copilot.publishing import outbox as O

PROVIDER = "linkedin"


def status(conn) -> dict:
    cfg = S.get(conn, "linkedin")
    try:
        have_client = bool(secrets.get("linkedin_client_id")) and bool(secrets.get("linkedin_client_secret"))
        store_ok = True
    except secrets.SecretStoreUnavailable:
        have_client, store_ok = False, False
    tok = secrets.token_info(conn, PROVIDER)
    days_left = None
    if tok and tok.get("expires_at"):
        exp = datetime.fromisoformat(tok["expires_at"].replace("Z", "+00:00"))
        days_left = (exp - datetime.now(timezone.utc)).days
    live_ready = bool(tok) and (days_left is None or days_left >= 0) and cfg.get("publish_mode") == "click"
    return {"config": cfg, "client_configured": have_client, "secret_store": store_ok, "token": tok,
            "token_days_left": days_left, "live_ready": live_ready,
            "mode_label": "LIVE click-to-publish available" if live_ready else "Assisted / dry run only (no LinkedIn token)"}


def confirm_code(post) -> str:
    """Short code derived from the approved hash: the user re-types it, proving they saw *this* version."""
    return (post["approved_hash"] or "")[:6].upper()


def assisted_package(conn, post_id: int) -> dict:
    post = W.get_post(conn, post_id)
    W.assert_approved(post)
    extras = json.loads(post["extras"] or "{}")
    return {"text": post["draft"], "chars": len(post["draft"] or ""), "has_visual": bool(post["visual_spec"]),
            "suggested_time": extras.get("suggested_time"),
            "steps": ["Open https://www.linkedin.com/feed/ and click 'Start a post'.",
                      "Paste the text (and attach the downloaded diagram PNG/SVG if any).",
                      "Post now, or use the clock icon to schedule (10 minutes to 3 months ahead).",
                      "Come back and click 'Mark as published' (paste the post URL if you like)."]}


def mark_published_manually(conn, post_id: int, url: str = "") -> None:
    post = W.get_post(conn, post_id)
    W.assert_approved(post)
    if post["state"] == "approved":
        W.transition(conn, post_id, "publishing", "human", "posted manually in LinkedIn composer")
    W.transition(conn, post_id, "published", "human", url or "manual")


def dry_run(conn, post_id: int, preview: bool = False) -> dict:
    """Show the exact requests live publishing would send. Nothing is sent.

    preview=True works on an UNAPPROVED post (pipeline output) and is labelled as such; it can never publish.
    """
    post = W.get_post(conn, post_id)
    if not preview:
        W.assert_approved(post)
    tok = secrets.token_info(conn, PROVIDER)
    author = (tok or {}).get("subject") or "urn:li:person:DRY-RUN"
    cfg = S.get(conn, "linkedin")
    headers = L.rest_headers("<redacted>", cfg["api_version"])
    conn.execute("INSERT INTO workflow_event(entity, from_state, to_state, actor, detail) VALUES (?,?,?,?,?)",
                 (f"post:{post_id}", post["state"], post["state"], "human", "dry run (nothing sent)"))
    from copilot.content import extras as X
    if preview and not post["approved_hash"]:
        meta = X.get(post).get("image")
        img = (Path(meta["path"]).read_bytes(), meta) if meta and Path(meta["path"]).exists() else None
    else:
        img = X.approved_image(post)
    steps = []
    image_urn = None
    if img:
        data, meta = img
        image_urn = "urn:li:image:DRY-RUN"
        steps = [{"method": "POST", "url": L.IMAGES_INIT_URL, "headers": headers,
                  "body": {"initializeUploadRequest": {"owner": author}}},
                 {"method": "PUT", "url": "<uploadUrl returned by step 1>", "bytes": len(data), "sha256": meta["sha256"]}]
    return {"mock": True, "method": "POST", "url": L.POSTS_URL, "headers": headers, "image_steps": steps,
            "body": L.build_post(author, post["draft"], image_urn, (img[1].get("alt") if img else "")),
            "unapproved_preview": bool(preview and not post["approved_hash"]),
            "note": "DRY RUN — nothing was sent to LinkedIn." + (" UNAPPROVED PREVIEW — needs human approval first."
                                                                    if preview and not post["approved_hash"] else "")}


def publish_live(conn, post_id: int, typed_code: str, transport=None) -> dict:
    st = status(conn)
    if not st["live_ready"]:
        raise PermissionError("live publishing unavailable: connect LinkedIn first (Settings → LinkedIn)")
    post = W.get_post(conn, post_id)
    W.assert_approved(post)
    if typed_code.strip().upper() != confirm_code(post):
        raise PermissionError("confirmation code does not match the approved version")
    tok = secrets.load_token(conn, PROVIDER)
    author = st["token"]["subject"]
    from copilot.content import extras as X
    img = X.approved_image(post)                 # raises if the image changed after approval
    image_urn = None
    tr = transport or L.UrllibTransport()
    if img and not conn.execute("SELECT 1 FROM outbox WHERE idempotency_key=?",
                                (f"linkedin-post:{post_id}:{post['approved_hash']}",)).fetchone():
        image_urn = L.upload_image(tr, tok["access_token"], st["config"]["api_version"], author, img[0])
    item = O.enqueue_post(conn, post_id, author, image_urn, img[1].get("alt", "") if img else "")
    result = O.process(conn, item, tr, tok["access_token"], st["config"]["api_version"])
    row = conn.execute("SELECT state, external_id, last_error FROM outbox WHERE id=?", (item,)).fetchone()
    return {"outbox_id": item, "result": result, **dict(row)}


# ---------------- OAuth (official 3-legged flow; the user signs in on linkedin.com) ----------------

_pending_states: dict[str, datetime] = {}


def begin_oauth(conn) -> str:
    cid = secrets.get("linkedin_client_id")
    if not cid:
        raise PermissionError("save your LinkedIn app Client ID / Secret in Settings first")
    url, state = L.authorization_url(cid, S.get(conn, "linkedin")["redirect_uri"], pysecrets.token_urlsafe(24))
    _pending_states[state] = datetime.now(timezone.utc)
    return url


def finish_oauth(conn, code: str, state: str, transport=None) -> dict:
    started = _pending_states.pop(state, None)
    if not started or datetime.now(timezone.utc) - started > timedelta(minutes=10):
        raise PermissionError("invalid or expired OAuth state (CSRF protection) — start again")
    transport = transport or L.UrllibTransport()
    cfg = S.get(conn, "linkedin")
    tok = L.exchange_code(transport, code, secrets.get("linkedin_client_id"), secrets.get("linkedin_client_secret"),
                          cfg["redirect_uri"])
    urn = L.member_urn(transport, tok["access_token"])
    exp = (datetime.now(timezone.utc) + timedelta(seconds=int(tok.get("expires_in", 0)))).strftime("%Y-%m-%dT%H:%M:%SZ")
    secrets.save_token(conn, PROVIDER, tok, urn, exp)
    return {"subject": urn, "expires_at": exp, "scope": tok.get("scope")}


def disconnect(conn) -> None:
    conn.execute("DELETE FROM oauth_token WHERE provider=?", (PROVIDER,))


def outbox_items(conn) -> list[dict]:
    return [dict(r) for r in conn.execute(
        "SELECT id, idempotency_key, action, state, attempts, next_attempt_at, external_id, last_error, updated_at "
        "FROM outbox ORDER BY id DESC")]
