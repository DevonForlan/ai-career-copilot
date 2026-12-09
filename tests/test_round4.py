"""Round 4: source discovery (SSRF guard, sanitising), pipeline (offline, fake LLM), KB dedupe, OCR normalisation,
diagram consistency, unapproved dry-run preview."""
import json
import socket
import struct
import zlib

import pytest

from copilot.content import discovery as D
from copilot.content import extras as X
from copilot.content import pipeline as PL
from copilot.content import workflow as W
from copilot.kb import dedupe as DD
from copilot.kb import store
from copilot.providers.llm import EgressGate, MockLLM
from copilot.visuals import diagram, dsl


def _resolver(ip):
    return lambda host, port, proto=0: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port))]


# ---------------------------------------------------------------- SSRF guard

@pytest.mark.parametrize("url", ["http://www.mongodb.com/docs/", "file:///etc/passwd", "https://evil.example.com/",
                                 "https://user:pw@www.mongodb.com/", "https://www.mongodb.com:8443/x",
                                 "https://www.linkedin.com/in/someone"])
def test_check_url_refuses(url):
    with pytest.raises(D.FetchRefused):
        D.check_url(url, resolver=_resolver("52.1.2.3"))


@pytest.mark.parametrize("ip", ["127.0.0.1", "10.0.0.5", "192.168.1.1", "169.254.169.254", "::1"])
def test_check_url_refuses_private_resolution(ip):
    with pytest.raises(D.FetchRefused):
        D.check_url("https://www.mongodb.com/docs/", resolver=lambda h, p, proto=0: [(0, 0, 0, "", (ip, p))])


def test_check_url_allows_public():
    assert D.check_url("https://www.mongodb.com/docs/manual/", resolver=_resolver("52.1.2.3"))


def test_sanitize_public_replaces_example_secrets():
    text, n = D.sanitize_public("connect with mongodb+srv://u:p@c0.example.net/db and password: hunter2")
    assert n == 2 and "mongodb+srv" not in text and "hunter2" not in text


# ---------------------------------------------------------------- discovery ranking / independence

SITEMAP = b"""<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url><loc>https://www.mongodb.com/docs/vector-search/hybrid-search/</loc><lastmod>2026-10-01</lastmod></url>
<url><loc>https://www.mongodb.com/docs/manual/v6.0/hybrid-search/</loc></url>
<url><loc>https://www.mongodb.com/docs/manual/sharding/</loc></url></urlset>"""
ARXIV = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>http://arxiv.org/abs/2611.00001v1</id>
<title>Hybrid retrieval for RAG</title><published>2026-11-20T00:00:00Z</published></entry></feed>"""


def fake_fetch(url):
    if "sitemap" in url:
        return SITEMAP
    if "arxiv" in url:
        return ARXIV
    if "api.github.com" in url:
        return b"[]"
    raise AssertionError(url)


def test_discover_dedupes_skips_old_versions_and_reports_independence(tmp_path):
    r = D.discover("hybrid search for RAG", tmp_path, fetch=fake_fetch, today="2026-12-09",
                   sitemaps=["https://www.mongodb.com/docs/x/sitemap-0.xml"], repos=[])
    urls = [c["url"] for c in r["picked"]]
    assert "https://www.mongodb.com/docs/vector-search/hybrid-search/" in urls
    assert not any("/v6.0/" in u for u in urls) and not any("sharding" in u for u in urls)
    assert r["independence"]["independent_orgs"] == 2 and r["independence"]["warning"] is None


def test_discover_warns_when_single_organisation(tmp_path):
    r = D.discover("hybrid search", tmp_path, fetch=lambda u: SITEMAP if "sitemap" in u else b"[]", today="2026-12-09",
                   sitemaps=["https://www.mongodb.com/docs/x/sitemap-0.xml"], repos=[])
    assert r["independence"]["warning"].startswith("INSUFFICIENT_INDEPENDENT_SOURCES")


# ---------------------------------------------------------------- pipeline (offline)

def _png():
    raw = b"\x00\xff\xff\xff"
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


PAGE = ("Hybrid search combines full-text and vector search results. The $rankFusion stage merges ranked results "
        "using reciprocal rank fusion. Hybrid search requires MongoDB 8.0 or later. ") * 4


def test_pipeline_end_to_end_offline(conn, tmp_path, monkeypatch):
    monkeypatch.setattr(D, "discover", lambda *a, **k: {
        "keywords": ["hybrid"], "candidates": 2, "errors": [],
        "independence": {"independent_orgs": 1, "warning": "INSUFFICIENT_INDEPENDENT_SOURCES: test"},
        "picked": [{"url": "https://www.mongodb.com/docs/vector-search/hybrid-search/", "title": "Hybrid", "kind": "docs",
                    "org": "MongoDB", "date": "", "version": "", "score": 1, "why": []}]})
    monkeypatch.setattr(D, "extract_text", lambda url, fetch=None: {"text": PAGE, "title": "Hybrid search", "versions": ["8.0"],
                                                                   "date": "", "truncated": False, "redacted_examples": 0})

    def fake_png(svg, out, **k):
        out.write_bytes(_png())
        return out
    monkeypatch.setattr(PL, "svg_to_png", fake_png)
    llm = MockLLM({"diagram_dsl": "title: Hybrid\ndirection: LR\nsearch[Hybrid search](service) -> llm[LLM](ai): results",
                   "fact_check": json.dumps({"sentences": [{"n": 1, "verdict": "supported", "claim_ids": ["C1"], "note": ""}]})})
    gate = EgressGate(llm, conn, [], mode="block")
    steps = []
    r = PL.generate(conn, "Hybrid search", gate, cache_dir=tmp_path / "c", image_dir=tmp_path / "img", progress=steps.append)
    post = W.get_post(conn, r["post_id"])
    ex = X.get(post)
    assert steps[0] == "discover_sources" and "dry_run_preview" in steps
    assert post["state"] == "in_review" and not post["approved_hash"]          # never auto-approved
    assert ex["discovery"]["independence"]["warning"]                           # insufficiency is recorded
    assert ex["cross_check"]["method"].startswith("LLM-assisted")              # labelled as not independent
    assert ex["image"]["bytes"] > 0 and ex["runs"][-1]["llm_calls"]
    assert "quality" in json.loads(post["review"])
    # every model call for this public workflow was labelled public
    assert all(c.data_level == "public" for c in llm.calls)
    # resumable: a second run does not re-discover or re-draft
    steps.clear()
    PL.generate(conn, "", gate, cache_dir=tmp_path / "c", image_dir=tmp_path / "img", post_id=r["post_id"], progress=steps.append)
    assert "discover_sources" not in steps and "draft" not in steps
    out = PL.export(conn, r["post_id"], tmp_path / "export")
    assert {"post.md", "sources.json", "checks.json", "diagram.png", "diagram.dsl.txt"} <= {p.name for p in out.iterdir()}


def test_pipeline_cancel(conn, tmp_path):
    with pytest.raises(PL.Cancelled):
        PL.generate(conn, "x", EgressGate(MockLLM(), conn, [], mode="block"), cache_dir=tmp_path, image_dir=tmp_path,
                    cancelled=lambda: True)


def test_preview_dry_run_never_requires_or_grants_approval(conn, tmp_path):
    from copilot.publishing import service as PS
    pid = W.create_post(conn, "t", "p", "deep_dive")
    with pytest.raises(Exception):
        PS.dry_run(conn, pid)                       # the real dry run still needs approval
    conn.execute("UPDATE post SET draft='hello' WHERE id=?", (pid,))
    p = PS.dry_run(conn, pid, preview=True)
    assert p["unapproved_preview"] and "UNAPPROVED" in p["note"]


# ---------------------------------------------------------------- diagram consistency

def test_combined_label_counts_when_every_part_is_mentioned():
    sp = dsl.parse("a[$rankFusion / $scoreFusion](service) -> b[LLM](ai)\nb -> c[Kafka](stream)")
    r = diagram.consistency(sp, "Use $rankFusion or $scoreFusion before the LLM.")
    assert r["not_mentioned_in_post"] == ["Kafka"]


# ---------------------------------------------------------------- KB dedupe (rules only, no model)

class NoModel(DD.Embedder):
    def __init__(self):
        self.model = None


def test_dedupe_reversible_and_never_verifies(conn):
    a = store.save_item(conn, kind="experience", title="DBA — Acme", body={"title": "DBA", "company": "Acme",
                        "start": "2021.03", "end": "2023.05", "bullets": ["MongoDB replica set operations"]})
    b = store.save_item(conn, kind="experience", title="DBA Acme MongoDB", body={"title": "DBA", "company": "Acme",
                        "start": "2021.03", "end": "2023.05", "bullets": ["MongoDB replica set operations"]})
    other = store.save_item(conn, kind="experience", title="Teacher", body={"start": "2015.01", "end": "2016.01"})
    cands = DD.candidates(conn, NoModel())
    assert len(cands) == 1 and {cands[0]["kept_id"], cands[0]["merged_id"]} == {a, b}
    conn.execute("""INSERT INTO kb_merge(kept_id, merged_id, kind, score, confidence, method, status)
                    VALUES (?,?,?,?,?,?,?)""", (cands[0]["kept_id"], cands[0]["merged_id"], "experience", 0.9, "low", "t", "suggested"))
    mid = conn.execute("SELECT id FROM kb_merge").fetchone()[0]
    DD.decide(conn, mid, "apply")
    visible = {i["id"] for i in store.list_items(conn, kind="experience")}
    assert len(visible & {a, b}) == 1 and other in visible
    assert all(i["verification"] == "unverified" for i in store.list_items(conn, include_merged=True))
    DD.decide(conn, mid, "undo")
    assert {a, b} <= {i["id"] for i in store.list_items(conn, kind="experience")}
    assert DD.candidates(conn, NoModel()) == []      # decided pairs are not suggested again


def test_rules_only_run_never_auto_applies(conn, tmp_path, monkeypatch):
    monkeypatch.setattr(DD, "Embedder", lambda cache: NoModel())
    for _ in range(2):
        store.save_item(conn, kind="note", title="MongoDB Atlas migration notes", body={"text": "MongoDB Atlas migration notes"})
    r = DD.run(conn, tmp_path)
    assert r["auto_applied_high_confidence"] == 0 and r["to_review"] == 1


# ---------------------------------------------------------------- OCR normalisation (no OCR engine needed)

def test_ocr_quality_flags():
    from copilot.kb import ocr
    assert ocr._quality("a")[0] and ocr._quality("@@##$$%%^^&&")[0]
    assert not ocr._quality("負責 MongoDB 叢集維運與效能調校")[0]


@pytest.mark.parametrize("loc,scope", [("Remote - EMEA", "country"), ("Remote, Americas", "country"),
                                       ("Remote (APAC)", "global"), ("Remote - Asia Pacific", "global"),
                                       ("Remote, Worldwide", "global"), ("Remote, Taiwan", "home")])
def test_remote_scope_regions(loc, scope):
    from copilot.matching.engine import remote_scope
    assert remote_scope({"workplace": "remote", "location": loc}, {"home_country": "Taiwan"}) == scope


def test_revision_notes_are_built_from_deterministic_findings():
    n = PL.revision_notes({"uncited_risky_sentences": ["It is 3x faster."], "unresolved_citations": ["C9"],
                           "experience_claims": ["We deployed it at scale."], "char_count": 3200},
                          {"findings": [{"code": "reworded_sentence", "text": "Hybrid search aggregates results."},
                                        {"code": "info_only", "text": "x"}]})
    assert "3x faster" in n and "[C9]" in n and "We deployed" in n and "own words" in n and "Shorten" in n
    assert "info_only" not in n and PL.revision_notes({}, None) == ""


# ---------------------------------------------------------------- Master Resume (synthetic records only)

def test_parse_ym_and_union():
    from datetime import date
    from copilot.resume import master as M
    assert M.parse_ym("2021.03") == (2021, 3) and M.parse_ym("2021年3月") == (2021, 3)
    assert M.parse_ym("Mar 2021") == (2021, 3) and M.parse_ym("至今", date(2026, 12, 1)) == (2026, 12)
    assert M.union_months([(0, 11), (6, 17), (30, 35)]) == 24       # 18 overlapping-merged + 6


def test_master_years_docx_and_zh_twin(conn, tmp_path):
    from datetime import date
    from copilot.resume import master as M
    e1 = store.save_item(conn, kind="experience", title="DBA — Example", body={"title": "DBA", "company": "Example",
                         "start": "2021.03", "end": "2023.02"})
    z1 = store.save_item(conn, kind="experience", title="資料庫管理師 — 範例", body={"title": "資料庫管理師", "company": "範例",
                         "start": "2021.03", "end": "2023.02"})
    conn.execute("UPDATE kb_item SET merged_into=? WHERE id=?", (e1, z1))
    store.save_item(conn, kind="experience", title="Engineer — Other", body={"title": "Engineer", "company": "Other",
                    "start": "2022.03", "end": "2024.02"})
    store.save_item(conn, kind="experience", title="Data Intern — Lab", body={"title": "Data Intern", "company": "Lab",
                    "start": "2020.07", "end": "2020.12"})
    y = M.years(conn, date(2026, 12, 1))
    assert y["full_time_years"] == 3.0 and y["overlap_months_removed"] == 12 and y["internship_years"] == 0.5
    zh = M.draft(conn, "zh", {"name": "Synthetic"})
    assert any(r["title"] == "資料庫管理師" for r in zh["experience"])
    en = M.draft(conn, "en", {"name": "Synthetic"})
    docx = M.to_docx(en, tmp_path / "m.docx")
    rep = M.ats_check(en, M.extract_all(docx, None))
    assert rep["passed"] and set(rep["parsers"]) == {"python-docx", "docx2txt"}


def test_ats_check_flags_lookalike_characters():
    from copilot.resume import master as M
    d = {"sections": {"summary": "Summary", "experience": "Experience", "skills": "Skills", "education": "Education",
                      "projects": "Projects"}, "experience": [], "education": [], "projects": [], "skills": []}
    r = M.ats_check(d, {"x": "Summary Experience Skills ⼯ﬁ"})
    assert not r["passed"] and r["parsers"]["x"]["lookalike_chars"] == 2


# ---------------------------------------------------------------- daily runner

def _runner(tmp_path):
    from copilot import db as DB
    from copilot.ops.runner import Runner
    DB.connect(tmp_path / "data" / "c.db").close()
    return Runner(tmp_path / "data" / "c.db", tmp_path, today="2026-12-09", sleep=lambda s: None)


def test_runner_resumes_retries_and_logs(tmp_path):
    r = _runner(tmp_path)
    calls = {"n": 0}

    def flaky(conn):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("transient")
        return {"ok": 1}
    r.step_reminders = flaky
    out = r.run(["backup", "reminders"])
    assert out["backup"]["ok"] and out["reminders"]["ok"] and calls["n"] == 2
    again = _runner(tmp_path).run(["backup", "reminders"])          # same day: resumes, does not repeat
    assert again["backup"] == {"skipped": "already done today"}
    events = [json.loads(l)["event"] for l in (tmp_path / "logs" / "daily-2026-12-09.jsonl").read_text(encoding="utf-8").splitlines()]
    assert "step_error" in events and events.count("start") == 2 and not (tmp_path / "data" / "ops" / "daily.lock").exists()


def test_runner_lock_prevents_overlap(tmp_path):
    from copilot.ops.runner import Locked
    r = _runner(tmp_path)
    r.lock.write_text("123")
    with pytest.raises(Locked):
        r.run(["reminders"])


def test_daily_draft_off_by_default(tmp_path):
    r = _runner(tmp_path)
    out = r.run(["daily_draft"])
    assert "skipped" in out["daily_draft"]["result"]


def test_list_markers_are_not_numeric_claims():
    from copilot.content import brief as B
    br = B.Brief("t", [B.Claim("C1", "x", "S1", "q", "fact")], [])
    rv = B.review_draft("Steps:\n1. Store the token.\n2. Resume later. It is 3x faster.", br, {"S1": "q"})
    assert rv.uncited_risky_sentences == ["It is 3x faster."]


def test_draft_versions_kept_and_edit_invalidates_approval(conn):
    from tests.test_services import approved_post
    pid = approved_post(conn)
    first = W.get_post(conn, pid)["draft"]
    W.update_draft(conn, pid, first + " edited")
    post = W.get_post(conn, pid)
    assert post["state"] == "drafting"
    with pytest.raises(W.TransitionError):
        W.assert_approved(post)
    assert X.get(post)["versions"][-1]["text"] == first


def test_coach_star_accepts_explicit_labels():
    from copilot.coach import interview as IV
    fb = IV.feedback("Tell me about a time you fixed an outage.",
                     "Situation: failovers were slow. Task: I owned the fix. Action: I reviewed the settings. "
                     "Result: failover dropped to 30 seconds.")
    assert all(fb["star"].values()) and fb["engine"] == "rules-v2"


def test_vendor_github_org_is_not_independent_of_vendor():
    assert D.org_of("https://github.com/mongodb-js/mongodb-mcp-server/releases/tag/v1") == "MongoDB"
    assert D.org_of("https://www.mongodb.com/docs/mcp-server/") == "MongoDB"
    assert D.org_of("https://github.com/someone/tool") == "GitHub:someone"
