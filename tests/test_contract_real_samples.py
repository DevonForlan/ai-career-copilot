"""Contract tests against REAL public job postings captured on 2026-12-06 (tests/fixtures/jobs_*_sample.json).

These guard the normalizers against the actual response shapes of the public ATS APIs.
"""
from copilot.jobs import normalize as N
from copilot.jobs import parse as P
from tests.conftest import load


def _norm(ats):
    fx = load(f"jobs_{ats}_sample.json")
    jobs_payload = fx["jobs"]
    payload = jobs_payload if ats == "lever" else {"jobs": jobs_payload}
    return N.NORMALIZERS[ats](payload, ats + "-sample")


def test_real_samples_normalize():
    for ats in ("greenhouse", "lever", "ashby"):
        jobs = _norm(ats)
        assert jobs, ats
        for j in jobs:
            assert j.title and j.source_job_id and j.url.startswith("https://"), (ats, j.title)
            assert len(j.description) > 200, (ats, j.title)
            assert "&lt;" not in j.description and "<p>" not in j.description
            assert j.workplace in ("remote", "hybrid", "onsite", "unknown")


def test_real_samples_parse_with_verbatim_evidence():
    for ats in ("greenhouse", "lever", "ashby"):
        for j in _norm(ats):
            facts = P.parse_job(j.title, j.description)
            assert any(f.fact_type == "visa" for f in facts)
            for f in facts:
                if f.evidence and f.fact_type != "seniority":
                    assert f.evidence in j.description, (ats, f)
