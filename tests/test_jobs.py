from copilot.jobs import normalize as N
from copilot.jobs import parse as P
from copilot.matching import engine


def _all_jobs(fx):
    return (N.from_greenhouse(fx["greenhouse"], "Example Data Co")
            + N.from_lever(fx["lever"], "Example Stream Co")
            + N.from_ashby(fx["ashby"], "Example Data Co"))


def test_normalize_shapes(jobs_fx):
    jobs = _all_jobs(jobs_fx)
    assert len(jobs) == 4
    gh = jobs[0]
    assert gh.source == "greenhouse" and gh.location == "Singapore"
    assert "<" not in gh.description and "Deep MongoDB expertise" in gh.description   # double-escaped HTML stripped
    lv = jobs[2]
    assert lv.workplace == "remote" and lv.salary_currency == "SGD" and "Hands-on with MongoDB" in lv.description
    assert lv.posted_at.startswith("2025-")
    ab = jobs[3]
    assert ab.workplace == "onsite" and ab.salary_min == 140000


def test_cross_source_dedup(jobs_fx):
    unique, dropped = N.dedup(_all_jobs(jobs_fx))
    assert len(unique) == 3
    assert dropped[0][1].source == "ashby"      # same role re-posted on a second board


def test_upsert_idempotent(conn, jobs_fx):
    jobs = _all_jobs(jobs_fx)
    N.upsert(conn, jobs)
    N.upsert(conn, jobs)
    assert conn.execute("SELECT COUNT(*) FROM job").fetchone()[0] == 4


def test_visa_four_states():
    assert P.classify_visa("Visa sponsorship is available for this role.").value == "CONFIRMED_AVAILABLE"
    assert P.classify_visa("We are unable to sponsor visas for this position.").value == "CONFIRMED_UNAVAILABLE"
    assert P.classify_visa("Candidates must have the right to work in the UK.").value == "CONFIRMED_UNAVAILABLE"
    assert P.classify_visa("This role requires work without sponsorship.").value == "CONFIRMED_UNAVAILABLE"
    nf = P.classify_visa("Great benefits and a friendly team.")
    assert nf.value == "NOT_SPECIFIED" and nf.evidence is None
    # big company name alone must not imply sponsorship
    assert P.classify_visa("Join Google-scale infrastructure work.").value == "NOT_SPECIFIED"


def test_skills_required_vs_preferred_with_evidence(jobs_fx):
    gh = N.from_greenhouse(jobs_fx["greenhouse"], "x")[0]
    facts = {f.value: f for f in P.extract_skills(gh.description)}
    assert facts["MongoDB"].fact_type == "skill_required"
    assert facts["Kubernetes"].fact_type == "skill_preferred"
    assert facts["Vector Search"].fact_type == "skill_preferred"
    for f in facts.values():
        assert f.evidence and f.evidence in gh.description      # every fact has a verbatim span


def test_min_years():
    assert P.extract_min_years("6+ years of experience operating databases").value == "6"
    assert P.extract_min_years("3-5 years of professional experience").value == "3"
    assert P.extract_min_years("no number here") is None


def test_llm_fact_evidence_must_exist():
    jd = "Strong Linux skills required."
    facts = [P.Fact("skill_required", "Linux", "Strong Linux skills required.", "llm:x"),
             P.Fact("skill_required", "Kubernetes", "Kubernetes experience", "llm:x"),   # hallucinated span
             P.Fact("visa", "NOT_SPECIFIED", None, "llm:x")]
    kept = P.verify_evidence(facts, jd)
    assert [f.value for f in kept] == ["Linux", "NOT_SPECIFIED"]


def test_match_is_explainable_and_ranks_sensibly(jobs_fx, persona):
    unique, _ = N.dedup(_all_jobs(jobs_fx))
    results = {}
    for j in unique:
        facts = P.parse_job(j.title, j.description)
        rep = engine.match(j.to_row(), facts, persona["profile"], persona["preferences"])
        results[j.title] = rep
        assert 0 <= rep.score <= 100
        assert abs(sum(d.weight for d in rep.dimensions) - 1.0) < 1e-9
        for d in rep.dimensions:
            for ev in d.evidence:
                if ev.get("jd"):
                    assert ev["jd"] in j.description or ev["jd"] == j.title
    dre = results["Senior Database Reliability Engineer, MongoDB"]
    uk = results["Data Engineer"]
    assert dre.hard_fail is None and dre.score >= 75
    assert uk.hard_fail == "JD explicitly states no visa sponsorship"
    assert any("Spark" in m for m in uk.dimensions[0].missing)
    assert any(s.startswith("Do NOT claim") for s in uk.resume_suggestions)


def test_unknown_workplace_outside_targets_scores_low(persona):
    # Regression from the live PoC (2026-12-06): Gurugram roles with no workplace field ranked near the top.
    rep = engine.match({"company": "c", "title": "Solutions Architect", "location": "Gurugram", "workplace": "unknown"},
                       [], persona["profile"], persona["preferences"])
    loc = next(d for d in rep.dimensions if d.name == "location")
    assert loc.score == 0.1 and loc.missing


def test_blocked_company(persona):
    rep = engine.match({"company": "Example Blocked Corp", "title": "Data Engineer"}, [], persona["profile"], persona["preferences"])
    assert rep.hard_fail and rep.score == 0
