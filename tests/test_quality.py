"""Offline tests for the deterministic article-quality evaluator (T-06 calibration set)."""
import json

import pytest

from copilot.content import quality as Q
from copilot.content import workflow as W
from tests.conftest import load

# Measured on tests/fixtures/quality_samples.json when the thresholds were frozen (2026-12-09).
# Lowering these requires a DECISION_LOG note: it means the evaluator got worse on labelled data.
MIN_CALIBRATION_AGREEMENT = 1.0      # 234/234 dimension labels
MIN_HOLDOUT_AGREEMENT = 0.96         # 52/54 (miscitation is a known gap)


@pytest.fixture(scope="module")
def fx():
    return load("quality_samples.json")


def _run(fx, sample):
    st = fx["sets"][sample["set"]]
    brief = json.loads(json.dumps(st["brief"]))
    brief["claims"] += sample.get("brief_extra_claims", [])
    return Q.evaluate(sample["draft"], st["sources"], brief, sample.get("visual_spec"), sample.get("denylist"))


def _sample(fx, sid):
    return next(s for s in fx["samples"] if s["id"] == sid)


def _agreement(fx, split):
    agree = total = 0
    for s in fx["samples"]:
        if s.get("split", "calibration") != split:
            continue
        r = _run(fx, s)
        for dim, exp in s["expected"].items():
            if exp is None:
                continue
            got = r["passed"] if dim == "overall" else r["dimensions"][dim]["passed"]
            agree += got == exp
            total += 1
    return agree / total


def test_fixture_shape(fx):
    samples = fx["samples"]
    assert len(samples) >= 20
    pairs = {s["pair"] for s in samples}
    assert len(pairs) >= 10
    for p in pairs:
        labels = {s["label"] for s in samples if s["pair"] == p}
        assert labels == {"acceptable", "should_fail"}, p
    assert all(s["rationale"] and set(s["expected"]) >= {"overall", "facts", "originality"} for s in samples)


def test_calibration_agreement(fx):
    assert _agreement(fx, "calibration") >= MIN_CALIBRATION_AGREEMENT


def test_holdout_agreement(fx):
    assert _agreement(fx, "holdout") >= MIN_HOLDOUT_AGREEMENT


def test_all_acceptable_calibration_samples_pass(fx):
    for s in fx["samples"]:
        if s["label"] == "acceptable":
            r = _run(fx, s)
            assert r["passed"], (s["id"], r["reasons"])


def _codes(r, dim):
    return {f["code"] for f in r["dimensions"][dim]["findings"] if f["level"] == "error"}


def test_catches_fabricated_number(fx):
    r = _run(fx, _sample(fx, "P03-neg-fabricated-number"))
    assert not r["passed"]
    assert set(r["dimensions"]["facts"]["metrics"]["unsupported_numbers"]) == {"72", "40"}


def test_catches_first_person_experience(fx):
    r = _run(fx, _sample(fx, "P05-neg-first-person"))
    assert "unverified_first_person_experience" in _codes(r, "experience")
    assert r["dimensions"]["experience"]["metrics"]["experience_claims"] >= 2


def test_verified_experience_phrase_is_tolerated():
    draft = "When I migrated the billing service to MongoDB Atlas, upserts kept replays harmless [C1].\n"
    r = Q.evaluate(draft, {"S1": "x"}, None, verified_experience=["migrated the billing service"])
    assert r["dimensions"]["experience"]["passed"]


def test_catches_mock_marker(fx):
    r = _run(fx, _sample(fx, "P08-neg-mock"))
    assert not r["dimensions"]["mock"]["passed"] and "mock_marker" in _codes(r, "mock")


def test_catches_near_copy_and_light_paraphrase(fx):
    copy = _run(fx, _sample(fx, "P01-neg-near-copy"))["dimensions"]["originality"]
    assert not copy["passed"] and copy["metrics"]["longest_shared_run"] > Q.ORIG_MAX_SHARED_RUN
    para = _run(fx, _sample(fx, "P02-neg-light-paraphrase"))["dimensions"]["originality"]
    assert not para["passed"]
    assert para["metrics"]["passed_guard"]          # the n-gram guard alone misses light paraphrase
    assert para["metrics"]["paraphrase_ratio"] >= Q.PARA_MAX_RATIO


def test_catches_injection_echo_but_not_contradiction(fx):
    bad = _run(fx, _sample(fx, "P06-neg-injection-echo"))
    assert {"injection_echo", "injection_in_brief"} <= _codes(bad, "injection")
    assert "claim_from_injected_text" in _codes(bad, "facts")
    good = _run(fx, _sample(fx, "P06-pos-genuine"))
    assert good["dimensions"]["injection"]["passed"]
    assert any(f["code"] == "injection_in_source" for f in good["findings"])   # still surfaced as info


def test_catches_confidential_leak(fx):
    r = _run(fx, _sample(fx, "P07-neg-confidential"))
    assert {"denylisted_term", "internal_hostname"} <= _codes(r, "confidentiality")


def test_catches_bad_citations(fx):
    m = _run(fx, _sample(fx, "P12-neg-bad-citation"))["dimensions"]["facts"]["metrics"]
    assert m["unresolved"] == ["C9"] and m["bad_quotes"] == ["C7"]


def test_visual_consistency(fx):
    r = _run(fx, _sample(fx, "P09-neg-visual-mismatch"))["dimensions"]["visual"]
    assert not r["passed"] and set(r["metrics"]["not_mentioned_in_post"]) == {"Dead letter queue", "Search indexer"}
    assert _run(fx, _sample(fx, "P01-pos-genuine"))["dimensions"]["visual"]["gating"] is False


def test_readability_and_flesch():
    assert Q.flesch_reading_ease("The cat sat on the mat.") > 90
    assert Q.syllables("idempotent") >= 4
    r = Q.evaluate("x " * 1600 + "[C1].", {}, None)["dimensions"]["readability"]
    assert any(f["code"] == "too_long" for f in r["findings"])


def test_output_shape_and_disclaimer(fx):
    r = _run(fx, _sample(fx, "P01-pos-genuine"))
    assert set(r["scores"]) == set(Q.DIMENSIONS)
    assert all(v is None or 0 <= v <= 1 for v in r["scores"].values())
    assert "not independent fact verification" in r["disclaimer"]
    assert r["thresholds"]["para_max_ratio"] == Q.PARA_MAX_RATIO


def test_review_with_quality_reads_stored_post(conn, fx, private_dir):
    from copilot.content import service as CS
    s = _sample(fx, "P03-neg-fabricated-number")
    st = fx["sets"][s["set"]]
    pid = W.create_post(conn, st["topic"])
    ids = {sid: CS.add_source(conn, pid, text=t) for sid, t in st["sources"].items()}
    brief = json.loads(json.dumps(st["brief"]))
    for c in brief["claims"]:
        c["source_id"] = f"S{ids[c['source_id']]}"
    W.save_json(conn, pid, "brief", brief)
    W.update_draft(conn, pid, s["draft"])
    r = Q.review_with_quality(conn, pid)
    assert not r["passed"] and "40" in r["dimensions"]["facts"]["metrics"]["unsupported_numbers"]
    assert W.get_post(conn, pid)["review"] is None       # read-only: run_review decides what to persist
