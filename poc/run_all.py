"""Run every Phase 0 PoC end-to-end on fixtures/mocks and write inspectable outputs to examples/poc_output/.

    python -m poc.run_all            # offline, deterministic, no keys, no network
    python -m poc.run_all --live     # additionally fetch REAL public job boards (read-only GET, keyless)

Nothing here publishes, applies, emails or messages anyone. MOCK results are labelled MOCK.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from copilot import db  # noqa: E402
from copilot.content import brief as B, workflow as W  # noqa: E402
from copilot.jobs import normalize as N, parse as P  # noqa: E402
from copilot.matching import engine  # noqa: E402
from copilot.providers.llm import EgressBlocked, EgressGate, LLMRequest, MockLLM  # noqa: E402
from copilot.publishing import linkedin as L, outbox as O  # noqa: E402
from copilot.resume import render as R  # noqa: E402
from copilot.tracker import email_classifier as E  # noqa: E402
from copilot.visuals import diagram as D  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
OUT = ROOT / "examples" / "poc_output"


def fx(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


def write(name, content):
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / name
    p.write_text(content if isinstance(content, str) else json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8")
    return p.relative_to(ROOT).as_posix()


def poc_jobs(conn, results):
    jobs_fx, persona = fx("synthetic_jobs.json"), fx("synthetic_profile.json")
    jobs = (N.from_greenhouse(jobs_fx["greenhouse"], "Example Data Co") + N.from_lever(jobs_fx["lever"], "Example Stream Co")
            + N.from_ashby(jobs_fx["ashby"], "Example Data Co"))
    unique, dropped = N.dedup(jobs)
    N.upsert(conn, unique)
    reports = []
    for j in unique:
        facts = P.parse_job(j.title, j.description)
        job_id = conn.execute("SELECT id FROM job WHERE source=? AND source_job_id=?", (j.source, j.source_job_id)).fetchone()[0]
        conn.executemany("INSERT INTO job_fact(job_id,fact_type,value,evidence,extractor) VALUES (?,?,?,?,?)",
                         [(job_id, f.fact_type, f.value, f.evidence, f.extractor) for f in facts])
        rep = engine.match(j.to_row(), facts, persona["profile"], persona["preferences"])
        conn.execute("INSERT OR REPLACE INTO job_match(job_id, rubric_version, score, hard_fail, report) VALUES (?,?,?,?,?)",
                     (job_id, rep.rubric_version, rep.score, rep.hard_fail, json.dumps(rep.to_dict(), ensure_ascii=False)))
        reports.append({"job": f"{j.company} — {j.title} ({j.location})", "score": rep.score, "hard_fail": rep.hard_fail,
                        "recommendation": rep.recommendation, "report": rep.to_dict()})
    reports.sort(key=lambda r: -r["score"])
    gap = [dict(r) for r in conn.execute("SELECT * FROM v_skill_demand ORDER BY jobs DESC, skill LIMIT 15")]
    results["jobs"] = {"fetched": len(jobs), "after_dedup": len(unique), "duplicates": len(dropped),
                       "ranking": [(r["score"], r["job"], r["hard_fail"]) for r in reports],
                       "output": write("job_match_reports.json", reports)}
    write("skill_demand.json", gap)


def poc_content(conn, results):
    c = fx("content_sources.json")
    llm = MockLLM(canned={"research_brief": json.dumps(c["canned_llm_brief"]), "post_draft": c["good_draft"]})
    gate = EgressGate(llm, conn, denylist=["Bank-X"])
    pid = W.create_post(conn, c["topic"], "Kafka / CDC", "engineering_lessons")
    W.transition(conn, pid, "researching", "system")
    br = B.build_brief(c["topic"], c["sources"], gate)
    W.save_json(conn, pid, "brief", br.to_dict())
    W.transition(conn, pid, "brief_ready", "system")
    W.transition(conn, pid, "drafting", "system")
    draft = gate.complete(LLMRequest("post_draft", "Write a LinkedIn post citing claims as [Cn].", json.dumps(br.to_dict()))).text
    W.update_draft(conn, pid, draft)
    rv = B.review_draft(draft, br, c["sources"], denylist=["Bank-X"])
    W.save_json(conn, pid, "review", rv.to_dict())
    W.transition(conn, pid, "in_review", "system")
    bad = B.review_draft(c["bad_draft"], br, c["sources"], denylist=["Bank-X"])
    blocked = False
    try:
        EgressGate(type("Remote", (MockLLM,), {"is_local": False, "name": "remote-mock"})(), conn, ["Bank-X"]).complete(
            LLMRequest("post_draft", "s", "Incident at Bank-X on 10.20.30.40"))
    except EgressBlocked:
        blocked = True
    results["content"] = {"mode": "MOCK LLM", "claims_kept": len(br.claims), "claims_rejected": len(br.rejected),
                          "good_draft_passed": rv.passed, "bad_draft_passed": bad.passed,
                          "bad_draft_problems": {"unresolved": bad.unresolved_citations, "experience_claims": len(bad.experience_claims),
                                                 "confidential": sorted({f["kind"] for f in bad.confidentiality}),
                                                 "originality_overlap": bad.originality["max_overlap"]},
                          "egress_blocked_confidential_prompt": blocked,
                          "output": write("research_brief_and_review.json", {"brief": br.to_dict(), "draft": draft,
                                                                             "review": rv.to_dict(), "bad_review": bad.to_dict()})}
    return pid, draft


def poc_visual(results, draft):
    spec = D.DiagramSpec("CDC into MongoDB: make replays harmless", [
        D.Node("src", "Source DB", "source"), D.Node("cdc", "CDC", "service"), D.Node("k", "Kafka", "stream"),
        D.Node("sink", "Sink", "service"), D.Node("m", "MongoDB", "store")],
        [D.Edge("src", "cdc", "commit log"), D.Edge("cdc", "k", "change events"), D.Edge("k", "sink", "at-least-once"),
         D.Edge("sink", "m", "upsert by PK")], caption="Same event applied twice → same document")
    results["visual"] = {"svg": write("cdc_diagram.svg", D.to_svg(spec)), "mermaid": write("cdc_diagram.mmd", D.to_mermaid(spec)),
                         "dot": write("cdc_diagram.dot", D.to_dot(spec)), "consistency_vs_post": D.consistency(spec, draft)}


def poc_publish(conn, results, pid):
    W.transition(conn, pid, "approved", "human", "PoC: simulated human approval")
    W.transition(conn, pid, "scheduled", "system", scheduled_for="2026-12-08T01:00:00Z")
    oid = O.enqueue_post(conn, pid, "urn:li:person:MOCK")
    t = L.MockTransport([L.HttpResponse(429, {"Retry-After": "90"}), L.HttpResponse(201, {"x-restli-id": "urn:li:share:MOCK1"})])
    t0 = datetime(2026, 12, 8, 1, 0, tzinfo=timezone.utc)
    log = [("t0", O.process(conn, oid, t, "MOCK", "202611", now=t0))]
    log.append(("t0+30s due?", bool(O.due(conn, t0 + timedelta(seconds=30)))))
    log.append(("t0+91s", O.process(conn, oid, t, "MOCK", "202611", now=t0 + timedelta(seconds=91))))
    log.append(("re-run", O.process(conn, oid, t, "MOCK", "202611")))
    results["publishing"] = {"mode": "MOCK transport (no LinkedIn call)", "log": log, "requests_sent": len(t.requests),
                             "post_state": W.get_post(conn, pid)["state"], "history": W.history(conn, pid),
                             "request_example": write("linkedin_post_request.json", t.requests[-1])}


def poc_resume(results):
    persona = fx("synthetic_profile.json")
    t = R.tailor(persona["master_resume"], ["MongoDB", "Replica Sets / HA", "Linux", "Python", "Kafka"], ["Kubernetes", "Vector Search"])
    out_docx = ROOT / "poc" / "output" / "tailored_resume.docx"      # git-ignored
    out_docx.parent.mkdir(parents=True, exist_ok=True)
    R.to_docx(t, str(out_docx))
    results["resume"] = {"markdown": write("tailored_resume.md", R.to_markdown(t)),
                         "truthfulness": write("resume_truthfulness.json", {"included": R.truthfulness_report(t), "excluded": t.excluded,
                                                                           "keyword_coverage": t.keyword_coverage}),
                         "docx": out_docx.relative_to(ROOT).as_posix() + " (git-ignored)", "excluded": len(t.excluded)}


def poc_tracker(conn, results):
    conn.execute("INSERT INTO application(company, title, status) VALUES ('Example Data Co','Senior DRE','preparing')")
    app_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    log = []
    for m in fx("emails.json") + [fx("emails.json")[0]]:
        log.append((m["id"], E.classify(m["subject"], m["body"]).category, E.apply_email(conn, app_id, m["id"], m["subject"], m["body"])))
    results["tracker"] = {"log": log, "final_status": conn.execute("SELECT status FROM application WHERE id=?", (app_id,)).fetchone()[0],
                          "funnel": [tuple(r) for r in conn.execute("SELECT * FROM v_application_funnel")]}


def poc_live_jobs(results, boards):
    import urllib.request
    ua = {"User-Agent": "personal-job-research/0.1"}
    urls = {"greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true",
            "lever": "https://api.lever.co/v0/postings/{}?mode=json",
            "ashby": "https://api.ashbyhq.com/posting-api/job-board/{}?includeCompensation=true"}
    out = []
    persona = fx("synthetic_profile.json")
    for ats, token in boards:
        t0 = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(urls[ats].format(token), headers=ua), timeout=30) as r:
                payload = json.loads(r.read())
            jobs = N.NORMALIZERS[ats](payload, token)
            relevant = [j for j in jobs if any(k in j.title.lower() for k in ("data", "database", "support", "solutions", "mongo", "ai "))]
            scored = sorted(((engine.match(j.to_row(), P.parse_job(j.title, j.description), persona["profile"], persona["preferences"]).score,
                              j.title, j.location) for j in relevant), reverse=True)[:5]
            out.append({"ats": ats, "board": token, "status": "ok", "jobs": len(jobs), "relevant": len(relevant),
                        "latency_s": round(time.time() - t0, 2), "top5_vs_synthetic_persona": scored})
        except Exception as e:   # noqa: BLE001 — PoC: record and continue
            out.append({"ats": ats, "board": token, "status": f"error: {e}"})
        time.sleep(1)
    results["live_jobs"] = {"mode": "LIVE public read-only GET", "boards": out, "output": write("live_job_probe.json", out)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--board", action="append", default=[], help="ats:token, e.g. greenhouse:mongodb")
    a = ap.parse_args()
    conn = db.connect(":memory:")
    results = {"run_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    poc_jobs(conn, results)
    pid, draft = poc_content(conn, results)
    poc_visual(results, draft)
    poc_publish(conn, results, pid)
    poc_resume(results)
    poc_tracker(conn, results)
    if a.live:
        boards = [tuple(b.split(":", 1)) for b in a.board] or [("greenhouse", "mongodb")]
        poc_live_jobs(results, boards)
    results["llm_audit_rows"] = conn.execute("SELECT COUNT(*) FROM llm_audit").fetchone()[0]
    print(json.dumps(results, indent=2, ensure_ascii=False, default=str))
    write("poc_summary.json", json.loads(json.dumps(results, default=str)))


if __name__ == "__main__":
    main()
