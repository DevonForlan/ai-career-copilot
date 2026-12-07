"""Phase 2–5 services: job pipeline, rubric-v2, Content Studio, diagram DSL, resume, tracker, publishing, web."""
import json

import pytest

from copilot import secrets, settings
from copilot.content import service as CS
from copilot.content import workflow as W
from copilot.jobs import service as JS
from copilot.jobs.parse import Fact
from copilot.kb import store
from copilot.matching import engine
from copilot.publishing import linkedin as L
from copilot.publishing import service as PS
from copilot.resume import service as RS
from copilot.tracker import service as TS
from copilot.visuals import dsl

GH = {"jobs": [
    {"id": 1, "title": "Senior Database Reliability Engineer", "location": {"name": "Singapore"},
     "absolute_url": "https://x/1", "content": "&lt;p&gt;5+ years with MongoDB and Python. We offer visa sponsorship.&lt;/p&gt;",
     "first_published": "2026-12-01"},
    {"id": 2, "title": "Software Engineer Intern", "location": {"name": "Singapore"}, "absolute_url": "https://x/2",
     "content": "Python", "first_published": "2026-12-01"},
    {"id": 3, "title": "Database Engineer", "location": {"name": "Gurugram, India"}, "absolute_url": "https://x/3",
     "content": "MongoDB", "first_published": "2026-12-01"},
]}
COMPANY = {"name": "ExampleCo", "ats": "greenhouse", "board_token": "exampleco"}


def seed_company(conn):
    conn.execute("INSERT INTO company(name, ats, board_token, status) VALUES ('ExampleCo','greenhouse','exampleco','target')")


def test_fetch_upsert_close_reopen(conn):
    seed_company(conn)
    r = JS.fetch_company(conn, COMPANY, getter=lambda url: GH)
    assert (r.status, r.fetched, r.new) == ("ok", 3, 3)
    r2 = JS.fetch_company(conn, COMPANY, getter=lambda url: {"jobs": GH["jobs"][:1]})
    assert r2.new == 0 and r2.closed == 2
    assert conn.execute("SELECT COUNT(*) FROM job WHERE closed_at IS NULL").fetchone()[0] == 1
    JS.fetch_company(conn, COMPANY, getter=lambda url: GH)            # postings re-appear
    assert conn.execute("SELECT COUNT(*) FROM job WHERE closed_at IS NULL").fetchone()[0] == 3
    assert conn.execute("SELECT COUNT(*) FROM job").fetchone()[0] == 3  # never duplicated


def test_fetch_error_is_reported_not_raised(conn):
    def boom(url):
        raise TimeoutError("slow")
    r = JS.fetch_company(conn, COMPANY, getter=boom)
    assert r.status == "error" and "TimeoutError" in r.errors[0]


def test_score_and_list_respects_preferences(conn):
    seed_company(conn)
    JS.fetch_company(conn, COMPANY, getter=lambda url: GH)
    store.save_skill(conn, "mongodb", "expert")
    settings.update(conn, "profile", total_years=8)
    assert JS.parse_and_score(conn) == 3
    visible = JS.list_jobs(conn)
    assert [j["title"] for j in visible] == ["Senior Database Reliability Engineer"]   # intern + Gurugram filtered
    allj = {j["title"]: j for j in JS.list_jobs(conn, include_hard_fail=True)}
    assert "title excluded" in allj["Software Engineer Intern"]["hard_fail"]
    assert "outside target" in allj["Database Engineer"]["hard_fail"]
    d = JS.job_detail(conn, visible[0]["id"])
    assert d["match"]["rubric_version"] == "rubric-v2"
    assert any(f["fact_type"] == "visa" and f["value"] == "CONFIRMED_AVAILABLE" for f in d["facts"])


def test_rubric_v2_weights_sum_to_one():
    assert abs(sum(engine.WEIGHTS.values()) - 1.0) < 1e-9


@pytest.mark.parametrize("loc,expect_fail,expect_score", [
    ("Remote - US only", False, 0.2),       # remote restricted to another region
    ("Remote - APAC", False, 1.0),
    ("Remote", False, 0.5),
    ("Tokyo, Japan", False, 0.8),
])
def test_rubric_v2_location(loc, expect_fail, expect_score):
    prefs = settings.DEFAULTS["preferences"]
    wp = "remote" if "Remote" in loc else "unknown"
    d, fail = engine._location_dim({"location": loc, "workplace": wp}, prefs)
    assert bool(fail) == expect_fail and d.score == expect_score


def test_rubric_v2_unknown_workplace_non_target_is_hard_fail_when_strict():
    prefs = dict(settings.DEFAULTS["preferences"], strict_location=True)
    rep = engine.match({"title": "Database Engineer", "location": "Tel Aviv, Israel", "workplace": "unknown", "company": "X"},
                       [], {"skills": {}, "total_years": 5}, prefs)
    assert rep.hard_fail and rep.recommendation == "skip"


def test_manual_job(conn):
    jid = JS.add_manual_job(conn, "Acme", "MongoDB DBA", "Taipei, Taiwan", "", "Requirements: MongoDB. No visa sponsorship.")
    d = JS.job_detail(conn, jid)
    assert d["job"]["source"] == "manual" and d["score"] is not None


# ---------------- Content Studio ----------------

SRC = ("Change streams allow applications to access real-time data changes without the complexity of tailing the oplog. "
       "Starting in MongoDB 4.0, you can open a change stream against a deployment. "
       "Applications can use resume tokens to continue a change stream after an interruption.")


def test_content_pipeline_with_mock_provider(conn, private_dir):
    pid = W.create_post(conn, "Change streams basics")
    with pytest.raises(ValueError):
        CS.research(conn, pid)                                   # no sources yet
    CS.add_source(conn, pid, text=SRC, title="docs")
    brief = CS.research(conn, pid)
    assert brief["provider"].startswith("mock") and brief["claims"] and not brief["rejected"]
    text = CS.generate_draft(conn, pid)
    assert text.startswith("[MOCK DRAFT")                        # never passes as real AI output
    rv = CS.run_review(conn, pid)
    assert W.get_post(conn, pid)["state"] == "in_review"
    if not rv["passed"]:
        with pytest.raises(W.TransitionError):
            CS.approve(conn, pid)
    CS.approve(conn, pid, acknowledge_issues=True)
    post = W.get_post(conn, pid)
    assert post["state"] == "approved" and post["approved_hash"] == W.text_hash(post["draft"])
    events = [r["actor"] for r in conn.execute("SELECT actor FROM workflow_event WHERE to_state='approved'")]
    assert events == ["human"]
    # every LLM call was audited (hash only)
    assert conn.execute("SELECT COUNT(*) FROM llm_audit WHERE provider='mock'").fetchone()[0] == 2


def test_confidential_draft_can_never_be_approved(conn, private_dir):
    settings.save_denylist(["PROJECT-FALCON"])
    pid = W.create_post(conn, "t")
    CS.add_source(conn, pid, text=SRC)
    CS.research(conn, pid)
    CS.generate_draft(conn, pid)
    CS.edit_draft(conn, pid, "We shipped PROJECT-FALCON last week [C1].\n\nReferences\n[C1]")
    CS.run_review(conn, pid)
    with pytest.raises(W.TransitionError, match="confidential"):
        CS.approve(conn, pid, acknowledge_issues=True)


def test_editing_approved_post_revokes_approval(conn, private_dir):
    pid = W.create_post(conn, "t")
    CS.add_source(conn, pid, text=SRC)
    CS.research(conn, pid); CS.generate_draft(conn, pid); CS.run_review(conn, pid)
    CS.approve(conn, pid, acknowledge_issues=True)
    CS.edit_draft(conn, pid, "changed text")
    post = W.get_post(conn, pid)
    assert post["state"] == "drafting" and post["approved_hash"] is None
    with pytest.raises(W.TransitionError):
        PS.dry_run(conn, pid)


def test_add_source_url_uses_fetcher(conn):
    pid = W.create_post(conn, "t")
    sid = CS.add_source(conn, pid, url="https://example.org/a", fetcher=lambda u: ("Body text " * 20, "Title A"))
    s = CS.sources_for(conn, pid)[0]
    assert s["id"] == sid and s["title"] == "Title A" and s["source_class"] == "primary"


def test_cloud_provider_blocked_on_confidential(conn, private_dir):
    from copilot.providers.llm import EgressBlocked, EgressGate, MockLLM

    class Cloud(MockLLM):
        name, is_local = "cloud", False
    settings.save_denylist(["SECRET-CUSTOMER"])
    gate = EgressGate(Cloud(), conn, settings.load_denylist())
    pid = W.create_post(conn, "t")
    CS.add_source(conn, pid, text=SRC + " SECRET-CUSTOMER uses it.")
    with pytest.raises(EgressBlocked):
        CS.research(conn, pid, llm=gate)
    assert conn.execute("SELECT blocked FROM llm_audit").fetchone()[0] == 1


def test_provider_selection_falls_back_to_mock_without_key(conn):
    from copilot.providers.llm import from_settings
    settings.update(conn, "providers", llm="anthropic")
    prov, label = from_settings(conn)
    assert prov.name == "mock" and "no API key" in label


# ---------------- diagram DSL ----------------

def test_dsl_parse_and_render():
    spec = dsl.parse("title: T\napp[Application](source) -> db[MongoDB](store): writes\ndb -> cs[Change stream](stream)")
    assert [n.id for n in spec.nodes] == ["app", "db", "cs"] and spec.edges[0].label == "writes"
    r = dsl.render("a -> b\nb -> c")
    assert r["svg"].startswith("<svg") and "graph" in r["mermaid"].lower() or "flowchart" in r["mermaid"].lower()


@pytest.mark.parametrize("bad,msg", [("a -> b\nb -> a", "cycle"), ("a[x](rocket)", "unknown kind"), ("??", "cannot parse")])
def test_dsl_errors(bad, msg):
    assert msg in dsl.render(bad)["error"]


def test_dsl_escapes_labels():
    assert "<script>" not in dsl.render("a[<script>alert(1)</script>] -> b")["svg"]


# ---------------- resume ----------------

def test_resume_only_uses_allowed_verified_records(conn, tmp_path):
    e = store.save_item(conn, kind="experience", title="DBA — Example", body={"company": "Example", "title": "DBA", "start": "2021-03"},
                        verification="verified", allowed_for_resume=True)
    store.save_item(conn, kind="achievement", title="a", body={"text": "Automated MongoDB backups with Python"}, parent_id=e,
                    verification="verified", allowed_for_resume=True)
    store.save_item(conn, kind="achievement", title="b", body={"text": "Secret customer migration"}, parent_id=e,
                    verification="verified", confidentiality="confidential", allowed_for_resume=True)
    store.save_item(conn, kind="achievement", title="c", body={"text": "Unverified claim about Kafka"}, parent_id=e,
                    verification="unverified", allowed_for_resume=True)
    store.save_skill(conn, "mongodb", "expert")
    settings.put(conn, "resume_header", {"name": "Alex Example", "email": "alex@example.com"})
    jid = JS.add_manual_job(conn, "Acme", "DBA", "Singapore", "", "Requirements: MongoDB, Kafka and Python.")
    r = RS.build(conn, job_id=jid, out_dir=tmp_path)
    md = r["markdown"]
    assert "Automated MongoDB backups" in md and "Secret customer" not in md and "Kafka" not in md.split("## Skills")[0]
    assert (tmp_path / r["docx_path"].split("\\")[-1].split("/")[-1]).exists()
    assert any("kafka" in w.lower() for w in r["report"]["warnings"])
    v = RS.get_version(conn, r["id"])
    assert v["truthfulness"]["bullets"][0]["record_id"].startswith("kb:")


# ---------------- tracker ----------------

def test_tracker_flow(conn):
    jid = JS.add_manual_job(conn, "Acme", "DBA", "Singapore", "", "MongoDB")
    aid = TS.from_job(conn, jid)
    assert TS.from_job(conn, jid) == aid                         # idempotent
    TS.set_status(conn, aid, "applied")
    assert TS.get(conn, aid)["applied_at"]
    r = TS.classify_pasted(conn, aid, "Interview invitation", "We would like to schedule an interview.")
    assert r["proposed_status"] == "interviewing" and r["would_apply"] and r["applied"] is None   # proposal only
    r2 = TS.classify_pasted(conn, aid, "Interview invitation", "We would like to schedule an interview.", apply=True)
    assert r2["applied"] == "interviewing"
    late = TS.classify_pasted(conn, aid, "Application received", "Thank you for applying, we received your application.", apply=True)
    assert late["applied"] is None                               # never moves backwards
    assert [e["to_status"] for e in TS.events(conn, aid)] == ["interested", "applied", "interviewing"]
    TS.update(conn, aid, next_action="follow up", next_action_due="2026-12-01")
    assert TS.due_followups(conn, "2026-12-07")[0]["id"] == aid


# ---------------- publishing ----------------

def approved_post(conn):
    pid = W.create_post(conn, "t")
    CS.add_source(conn, pid, text=SRC)
    CS.research(conn, pid); CS.generate_draft(conn, pid); CS.run_review(conn, pid)
    CS.approve(conn, pid, acknowledge_issues=True)
    return pid


def test_dry_run_sends_nothing_and_stays_approved(conn, private_dir):
    pid = approved_post(conn)
    req = PS.dry_run(conn, pid)
    assert req["mock"] is True and req["headers"]["Authorization"] == "Bearer <redacted>"
    assert W.get_post(conn, pid)["state"] == "approved"
    assert conn.execute("SELECT COUNT(*) FROM outbox").fetchone()[0] == 0


def test_live_publish_requires_token_and_code(conn, private_dir):
    pid = approved_post(conn)
    with pytest.raises(PermissionError, match="connect LinkedIn"):
        PS.publish_live(conn, pid, "x")
    secrets.save_token(conn, "linkedin", {"access_token": "tok", "scope": "w_member_social"}, "urn:li:person:me",
                       "2099-01-01T00:00:00Z")
    with pytest.raises(PermissionError, match="confirmation code"):
        PS.publish_live(conn, pid, "WRONG")
    t = L.MockTransport()
    r = PS.publish_live(conn, pid, PS.confirm_code(W.get_post(conn, pid)), transport=t)
    assert r["result"] == "succeeded" and W.get_post(conn, pid)["state"] == "published"
    assert len(t.requests) == 1 and t.requests[0]["body"]["author"] == "urn:li:person:me"


def test_publish_mode_off_disables_live(conn, private_dir):
    secrets.save_token(conn, "linkedin", {"access_token": "tok"}, "urn:li:person:me", "2099-01-01T00:00:00Z")
    settings.update(conn, "linkedin", publish_mode="off")
    assert PS.status(conn)["live_ready"] is False


def test_manual_publish_assist(conn, private_dir):
    pid = approved_post(conn)
    pkg = PS.assisted_package(conn, pid)
    assert pkg["text"] == W.get_post(conn, pid)["draft"] and any("schedule" in s for s in pkg["steps"])
    PS.mark_published_manually(conn, pid, "https://www.linkedin.com/feed/update/x")
    assert W.get_post(conn, pid)["state"] == "published"


def test_oauth_state_is_checked(conn):
    secrets.set("linkedin_client_id", "cid"); secrets.set("linkedin_client_secret", "cs")
    url = PS.begin_oauth(conn)
    assert "w_member_social" in url and "state=" in url
    with pytest.raises(PermissionError, match="state"):
        PS.finish_oauth(conn, "code", "forged-state")
    state = url.split("state=")[1].split("&")[0]
    t = L.MockTransport(script=[L.HttpResponse(200, {}, json.dumps({"access_token": "A", "expires_in": 5184000, "scope": "openid,w_member_social"}).encode()),
                                L.HttpResponse(200, {}, json.dumps({"sub": "abc"}).encode())])
    info = PS.finish_oauth(conn, "code", state, transport=t)
    assert info["subject"] == "urn:li:person:abc" and PS.status(conn)["token_days_left"] >= 59
    with pytest.raises(PermissionError):
        PS.finish_oauth(conn, "code", state, transport=t)          # state is single-use


def test_role_fit_does_not_match_on_generic_word():
    prefs = {"target_titles": ["Data Engineer"]}
    assert engine._role_fit({"title": "Community Engagement Manager, Data Centres"}, prefs).score <= 0.5
    assert engine._role_fit({"title": "Senior Data Engineer"}, prefs).score == 1.0


def test_jd_without_tech_skills_is_not_neutral():
    prefs = dict(settings.DEFAULTS["preferences"])
    job = {"title": "Marketing Lead", "location": "Singapore", "workplace": "onsite", "company": "X"}
    rep = engine.match(job, [], {"skills": {}, "total_years": 5}, prefs)
    assert rep.dimensions[0].score == 0.2 and "non-technical" in rep.dimensions[0].note
    tech = engine.match(job, [Fact("skill_required", "mongodb", "MongoDB", "rules:v1")],
                        {"skills": {"mongodb": {"level": "expert"}}, "total_years": 5}, prefs)
    assert tech.score > rep.score
