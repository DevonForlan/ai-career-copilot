"""End-to-end application-flow test on REAL public job postings with the SYNTHETIC persona (never the real user).

For each job: tracker entry → tailored resume (DOCX/MD) → cover letter (evidence-only) → application package zip
→ interview questions + rule-based feedback on a synthetic STAR answer → status 'preparing'.
Nothing is submitted, sent or applied for; the final status is deliberately NOT 'applied'.
Usage:  .venv\\Scripts\\python scripts\\e2e_application.py [--n 3] [--out docs\\test_runs\\application_e2e]
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from copilot import db, settings as S  # noqa: E402
from copilot.apply import cover_letter as CL  # noqa: E402
from copilot.coach import interview as IV  # noqa: E402
from copilot.jobs import service as JS  # noqa: E402
from copilot.kb import store  # noqa: E402
from copilot.resume import service as RS  # noqa: E402
from copilot.tracker import service as TS  # noqa: E402

STAR = ("Situation: a customer of our systems integrator ran a three-node MongoDB replica set behind a payments "
        "service, and every planned maintenance window caused failovers that took several minutes, which their "
        "operations team escalated twice. Task: I owned the investigation and the fix, with the constraint that we "
        "could not change application code before their quarter-end freeze. Action: I reviewed the election and "
        "heartbeat settings, traced the driver's server-selection timeouts, set up a staging copy to reproduce the "
        "delay, and ran repeatable failover drills. I documented a runbook, added stepDown-based maintenance steps "
        "and worked with their developers to align the driver retry settings. Result: in the next three drills the "
        "failover time dropped from about four minutes to under 30 seconds, and the runbook became their standard.")


def seed_persona(conn, persona: dict) -> None:
    m = persona["master_resume"]
    S.put(conn, "resume_header", m["header"])
    store.save_item(conn, kind="profile", title=m["header"]["name"], body={"summary": m["summary"]},
                    verification="verified", confidentiality="personal", allowed_for_resume=True)
    for e in m["experience"]:
        start, _, end = e["dates"].partition("–")
        eid = store.save_item(conn, kind="experience", title=f"{e['title']} — {e['company']}",
                              body={"title": e["title"], "company": e["company"], "start": start.strip(), "end": end.strip()},
                              verification="verified", confidentiality="personal", allowed_for_resume=True)
        for b in e["bullets"]:
            store.save_item(conn, kind="achievement", title=b["text"][:80], body={"text": b["text"]}, parent_id=eid,
                            verification=b["verification"], confidentiality="personal",
                            allowed_for_resume=b["allowed_for_resume"])
    for skill, v in persona["profile"]["skills"].items():
        store.save_skill(conn, skill, v["level"])
    p = S.get(conn, "profile")
    p.update({"total_years": persona["profile"]["total_years"], "years_evidence": "synthetic persona"})
    S.put(conn, "profile", p)
    conn.commit()


def copy_jobs(src, dst, n: int) -> list[int]:
    rows = src.execute("""SELECT j.* FROM job j JOIN job_match m ON m.job_id=j.id
                          WHERE j.closed_at IS NULL AND m.hard_fail IS NULL AND m.score>=60
                          AND (j.title LIKE '%Database%' OR j.title LIKE '%Data Engineer%' OR j.title LIKE '%Solutions Architect%'
                               OR j.title LIKE '%Solutions Engineer%' OR j.title LIKE '%Support Engineer%'
                               OR j.title LIKE '%Reliability%' OR j.title LIKE '%DBA%')
                          ORDER BY m.score DESC LIMIT ?""", (n,)).fetchall()
    ids = []
    for r in rows:
        cols = [k for k in r.keys() if k != "id"]
        cur = dst.execute(f"INSERT INTO job({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", [r[k] for k in cols])
        ids.append(cur.lastrowid)
    dst.commit()
    return ids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--out", default=str(ROOT / "docs" / "test_runs" / "application_e2e"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    persona = json.loads((ROOT / "tests" / "fixtures" / "synthetic_profile.json").read_text(encoding="utf-8"))
    tmp = Path(tempfile.mkdtemp(prefix="copilot-e2e-"))
    conn = db.connect(tmp / "e2e.db")
    seed_persona(conn, persona)
    src = db.connect(ROOT / "data" / "copilot.db", migrate_db=False)
    job_ids = copy_jobs(src, conn, a.n)
    JS.parse_and_score(conn)
    conn.commit()
    results = []
    for jid in job_ids:
        t0 = time.time()
        job = dict(conn.execute("SELECT id, company, title, location, workplace, url FROM job WHERE id=?", (jid,)).fetchone())
        match = dict(conn.execute("SELECT score, hard_fail, rubric_version FROM job_match WHERE job_id=?", (jid,)).fetchone())
        app_id = TS.from_job(conn, jid)
        res = RS.build(conn, job_id=jid, application_id=app_id, label="e2e", out_dir=tmp / "resumes")
        letter = CL.draft(conn, jid)
        pkg = CL.package(conn, jid, letter["id"], out_dir=tmp / "packages", resume_dir=tmp / "resumes")
        facts = [dict(r) for r in conn.execute("SELECT fact_type, value FROM job_fact WHERE job_id=?", (jid,))]
        qs = IV.questions(dict(conn.execute("SELECT * FROM job WHERE id=?", (jid,)).fetchone()), facts)
        fb = IV.feedback(qs[0]["question"], STAR) if qs else {}
        TS.set_status(conn, app_id, "preparing", "e2e test: package built, NOT submitted")
        conn.commit()
        dest = out / f"{job['company'].lower().replace(' ', '-')}-{jid}"
        dest.mkdir(exist_ok=True)
        shutil.copy(pkg, dest / Path(pkg).name)
        results.append({
            "job": job, "match": match, "application_status": TS.get(conn, app_id)["status"],
            "resume": {k: res.get(k) for k in ("version_id", "warnings", "matched_skills", "missing_skills") if k in res},
            "cover_letter": {"chars": len(letter.get("text", "")),
                             "gaps_not_claimed": letter["report"].get("gaps_not_claimed"),
                             "unsupported": letter["report"].get("unsupported"),
                             "evidence_used": len(letter["report"].get("evidence", []))},
            "package": Path(pkg).name, "interview_questions": len(qs),
            "question_categories": sorted({q["category"] for q in qs}),
            "feedback_on_synthetic_star": {k: fb.get(k) for k in ("score", "star", "tips") if k in fb},
            "seconds": round(time.time() - t0, 2)})
    summary = {"persona": "SYNTHETIC (tests/fixtures/synthetic_profile.json) — not the real user",
               "jobs_source": "real public ATS postings copied from local DB (top rubric scores, relevant titles)",
               "submitted": False, "results": results}
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps({"jobs": len(results), "out": str(out),
                      "statuses": [r["application_status"] for r in results],
                      "scores": [r["match"]["score"] for r in results]}, ensure_ascii=False))
    conn.close()
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
