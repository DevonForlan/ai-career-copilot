"""Offline regression test for the rule parser against the AI-assisted JD annotation set.

Labels in tests/fixtures/jd_annotations.json were made by Claude from public JD text (method "ai_assisted:claude",
2026-12-09) — a technical annotation, NOT the user's preference. Only short JD excerpts are stored; the parser is
re-run on them. Thresholds sit slightly below the values measured after the rules:v2 calibration
(docs/research/JD_ANNOTATION_REPORT.md). Fixes were tuned on the dev split only; the test split is held out.
"""
import json

import pytest

from copilot.jobs.parse import SKILLS
from copilot.matching import evaluate as E

DATA = E.load()
JOBS = DATA["jobs"]

# measured (fixture == full-DB text) → threshold
MIN_F1 = {
    "dev": {"required_skills": 0.92, "preferred_skills": 0.83, "any_skills": 0.94, "visa": 0.83,
            "min_years": 0.97, "seniority": 0.95, "remote_scope": 0.82},
    "test": {"required_skills": 0.78, "preferred_skills": 0.58, "any_skills": 0.90, "visa": 0.64,
             "min_years": 0.82, "seniority": 0.88, "remote_scope": 0.82},
}


def _norm(s):
    return " ".join(s.split())


def test_fixture_shape_and_provenance():
    assert len(JOBS) >= 50
    assert sum(j["split"] == "test" for j in JOBS) >= 20
    assert len({j["id"] for j in JOBS}) == len(JOBS)
    assert DATA["meta"]["annotator_method"] == "ai_assisted:claude"
    assert E.FIXTURE.stat().st_size < 300_000
    raw = E.FIXTURE.read_text(encoding="utf-8")
    assert '"description"' not in raw                      # full JDs are never stored
    for j in JOBS:
        assert j["annotator_method"] == "ai_assisted:claude" and j["annotated_at"] == "2026-12-09"
        assert j["url"].startswith("https://")
        assert all(len(x) <= E.EXCERPT_MAX for x in j["excerpts"])


def test_labels_use_canonical_vocabulary_and_carry_evidence():
    for j in JOBS:
        L, ev = j["labels"], j["evidence"]
        assert L["visa"] in ("CONFIRMED_AVAILABLE", "CONFIRMED_UNAVAILABLE", "NOT_SPECIFIED")
        assert L["workplace"] in ("onsite", "hybrid", "remote", "unknown")
        assert L["remote_scope"] in (None, "home", "global_or_regional", "country", "unknown")
        assert set(L["required_skills"]) | set(L["preferred_skills"]) <= set(SKILLS)
        assert not set(L["required_skills"]) & set(L["preferred_skills"])
        if L["visa"] != "NOT_SPECIFIED":                    # explicit visa state needs a JD quote — never inferred
            assert ev.get("visa")
        for s in L["required_skills"] + L["preferred_skills"]:
            assert ev["skills"].get(s), (j["id"], s)
        quotes = [v for k, v in ev.items() if isinstance(v, str)] + list(ev.get("skills", {}).values())
        assert all(len(q) <= 200 for q in quotes), j["id"]


def test_evidence_quotes_are_in_stored_excerpts():
    """Gold quotes must be recoverable from the excerpts (or title/location) — keeps the offline set honest."""
    missing = []
    for j in JOBS:
        hay = _norm("\n".join([j["title"], j["location"] or "", *j["excerpts"]]))
        ev = j["evidence"]
        for q in [v for k, v in ev.items() if isinstance(v, str)] + list(ev.get("skills", {}).values()):
            if _norm(q) not in hay:
                missing.append((j["id"], q[:60]))
    assert not missing, missing[:10]


@pytest.mark.parametrize("split", ["dev", "test"])
def test_parser_meets_minimum_f1(split):
    res = E.run("fixture", split)
    assert not res["missing_in_source"]
    got = {k: res["metrics"][k]["f1"] for k in MIN_F1[split]}
    low = {k: (got[k], t) for k, t in MIN_F1[split].items() if got[k] < t}
    assert not low, f"{split}: F1 below threshold {low}"


def test_known_v1_errors_stay_fixed():
    from copilot.jobs import parse as P
    # export-control wording is not a visa statement
    assert P.classify_visa("must be able to work under U.S. export laws without sponsorship for an export license.").value \
        == "NOT_SPECIFIED"
    # company boilerplate "customers" is not a customer-facing duty; advising customers is
    assert "Customer-facing" not in {f.value for f in P.extract_skills("Trusted by 10,000 customers worldwide.")}
    assert "Customer-facing" in {f.value for f in P.extract_skills("You will work directly with customers on demos.")}
    # Go as a language, not a verb
    assert "Go" in {f.value for f in P.extract_skills("Backend experience in Python or Go.")}
    assert "Go" not in {f.value for f in P.extract_skills("Ready to go and build things.")}
    # CJK-adjacent terms and Japanese years
    assert "GCP" in {f.value for f in P.extract_skills("AWS、Azure、Google Cloudなどのクラウド経験")}
    assert P.extract_min_years("Software Developerなどで3年以上の経験があること").value == "3"
    # soft/preferred years are not the requirement
    assert P.extract_min_years("Ideally, 12+ years of related experience, minimum 7 years of pre-sales experience").value == "7"
    # tech named only under a company-boilerplate heading is not asked of the candidate
    jd = "Requirements\nPython experience\nAbout Acme\nAcme runs on AWS and Kafka."
    assert {f.value for f in P.extract_skills(jd)} == {"Python"}
    assert P.extract_seniority("Forward Deployed Engineer Intern").value == "junior"
