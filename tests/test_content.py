import json

import pytest

from copilot.content import brief as B
from copilot.content import guards as G
from copilot.content import workflow as W
from copilot.providers.llm import EgressBlocked, EgressGate, LLMRequest, MockLLM


class RemoteMock(MockLLM):
    """A mock that pretends to be an external API so the egress gate applies."""
    name, is_local = "remote-mock", False


def test_confidential_scan():
    text = ("conn mongodb://admin:pw@db1.corp:27017 on 10.1.2.3, key AKIAABCDEFGHIJKLMNOP, "
            "password: hunter2, host billing-db.internal, customer Bank-X; public doc ip 203.0.113.5")
    kinds = {f.kind for f in G.scan_confidential(text, denylist=["Bank-X"]).findings}
    assert {"connection_string", "private_ipv4", "aws_access_key", "password_assignment",
            "internal_hostname", "denylisted_term"} <= kinds
    assert not any(f.match == "203.0.113.5" for f in G.scan_confidential(text).findings)
    red, n = G.redact(text, ["Bank-X"])
    assert "Bank-X" not in red and "10.1.2.3" not in red and n >= 6


def test_egress_gate_blocks_and_audits(conn):
    llm = RemoteMock()
    gate = EgressGate(llm, conn, denylist=["Bank-X"], mode="block")
    with pytest.raises(EgressBlocked):
        gate.complete(LLMRequest("post_draft", "sys", "Our Bank-X cluster at 10.0.0.5 failed"))
    assert llm.calls == []                                    # nothing left the machine
    gate.complete(LLMRequest("post_draft", "sys", "Explain MongoDB write concern"))
    rows = conn.execute("SELECT purpose, blocked FROM llm_audit ORDER BY id").fetchall()
    assert [tuple(r) for r in rows] == [("post_draft", 1), ("post_draft", 0)]


def test_egress_gate_redact_mode(conn):
    llm = RemoteMock()
    EgressGate(llm, conn, denylist=["Bank-X"], mode="redact").complete(
        LLMRequest("jd_extract", "sys", "Bank-X uses 192.168.1.10"))
    assert "Bank-X" not in llm.calls[0].prompt and "[REDACTED:" in llm.calls[0].prompt


def test_provider_data_level_ceiling(conn):
    class FreeTier(RemoteMock):
        name, max_data_level = "gemini-free-mock", "public"
    llm = FreeTier()
    gate = EgressGate(llm, conn)
    gate.complete(LLMRequest("topic_scan", "s", "Summarise this public MongoDB release note", data_level="public"))
    with pytest.raises(EgressBlocked):
        gate.complete(LLMRequest("resume_tailor", "s", "My work history ...", data_level="personal"))
    assert len(llm.calls) == 1


def test_brief_drops_unverifiable_quotes(content_fx):
    llm = MockLLM(canned={"research_brief": json.dumps(content_fx["canned_llm_brief"])})
    br = B.build_brief(content_fx["topic"], content_fx["sources"], llm)
    assert [c.id for c in br.claims] == ["C1", "C2", "C3"]
    assert len(br.rejected) == 1 and "exactly-once" in br.rejected[0]["claim"]   # injected/fabricated claim dropped
    assert "untrusted" in llm.calls[0].system


def test_review_good_draft_passes(content_fx):
    llm = MockLLM(canned={"research_brief": json.dumps(content_fx["canned_llm_brief"])})
    br = B.build_brief(content_fx["topic"], content_fx["sources"], llm)
    rv = B.review_draft(content_fx["good_draft"], br, content_fx["sources"], denylist=["Bank-X"])
    assert rv.passed, rv


def test_review_bad_draft_fails_every_check(content_fx):
    llm = MockLLM(canned={"research_brief": json.dumps(content_fx["canned_llm_brief"])})
    br = B.build_brief(content_fx["topic"], content_fx["sources"], llm)
    rv = B.review_draft(content_fx["bad_draft"], br, content_fx["sources"], denylist=["Bank-X"])
    assert not rv.passed
    assert rv.unresolved_citations == ["C9"]
    assert rv.experience_claims                    # "I deployed ..." without a verified KB record
    assert rv.uncited_risky_sentences              # "10x faster" uncited
    assert {c["kind"] for c in rv.confidentiality} >= {"private_ipv4", "denylisted_term"}
    assert not rv.originality["passed"]            # second sentence copied from S1


def test_originality_thresholds():
    src = {"S": "the quick brown fox jumps over the lazy dog near the river bank every single morning"}
    assert G.originality("Foxes are fast; dogs are lazy. That is my summary.", src).passed
    assert not G.originality("the quick brown fox jumps over the lazy dog near the river bank every single morning", src).passed


def test_workflow_approval_gate(conn):
    pid = W.create_post(conn, "CDC idempotency")
    for s in ("researching", "brief_ready", "drafting"):
        W.transition(conn, pid, s, "system")
    W.update_draft(conn, pid, "v1 text")
    W.transition(conn, pid, "in_review", "system")
    with pytest.raises(W.TransitionError):
        W.transition(conn, pid, "approved", "llm:mock")          # machines cannot approve
    W.transition(conn, pid, "approved", "human")
    W.transition(conn, pid, "scheduled", "system", scheduled_for="2026-12-08T01:00:00Z")
    W.update_draft(conn, pid, "v2 text — edited after approval")  # edit invalidates approval
    post = W.get_post(conn, pid)
    assert post["state"] == "drafting" and post["approved_at"] is None
    with pytest.raises(W.TransitionError):
        W.assert_approved(post)
    with pytest.raises(W.TransitionError):
        W.transition(conn, pid, "published", "system")           # illegal jump
