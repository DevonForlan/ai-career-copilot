import json

from copilot import db
from copilot.resume import render as R
from copilot.tracker import email_classifier as E
from copilot.visuals import diagram as D
from tests.conftest import load


def test_tailor_respects_truthfulness_and_confidentiality(persona):
    t = R.tailor(persona["master_resume"], ["MongoDB", "Kafka", "Linux"], ["RAG"])
    ids = [b.record_id for r in t.experience for b in r["bullets"]]
    assert "kb:ach-4" not in ids                           # confidential (customer + IP)
    assert "kb:ach-5" not in ids                           # unverified
    reasons = {e["record_id"]: e["reason"] for e in t.excluded}
    assert "confidential" in reasons["kb:ach-4"] and "unverified" in reasons["kb:ach-5"]
    assert ids[0] in ("kb:ach-1", "kb:ach-2")              # most JD-relevant first
    assert t.keyword_coverage["MongoDB"] and t.keyword_coverage["Kafka"]
    md = R.to_markdown(t)
    assert "10.20.30.40" not in md and "Bank-X" not in md
    rep = R.truthfulness_report(t)
    assert all(r["record_id"].startswith("kb:") for r in rep)


def test_rewrite_guard():
    orig = "Operated 40+ MongoDB replica sets for enterprise customers."
    assert R.check_rewrite(orig, "Ran 40+ MongoDB replica sets for large enterprises.") == []
    probs = R.check_rewrite(orig, "Operated 120 MongoDB and Kubernetes clusters, cutting costs 30%.")
    assert any("numbers" in p for p in probs) and any("Kubernetes" in p for p in probs)


def test_docx_written(persona, tmp_path):
    t = R.tailor(persona["master_resume"], ["MongoDB"], [])
    out = tmp_path / "r.docx"
    R.to_docx(t, str(out))
    from docx import Document
    text = "\n".join(p.text for p in Document(str(out)).paragraphs)
    assert "Experience" in text and "Alex Example" in text and "10.20.30.40" not in text


SPEC = D.DiagramSpec("CDC into MongoDB", [
    D.Node("pg", "PostgreSQL", "source"), D.Node("dbz", "Debezium", "service"),
    D.Node("k", "Kafka", "stream"), D.Node("sink", "Sink Connector", "service"), D.Node("m", "MongoDB", "store")],
    [D.Edge("pg", "dbz", "WAL"), D.Edge("dbz", "k", "change events"), D.Edge("k", "sink"), D.Edge("sink", "m", "upsert by key")],
    caption="Idempotent upserts make at-least-once delivery safe")


def test_diagram_renders_all_formats():
    assert SPEC.validate() == []
    svg = D.to_svg(SPEC)
    assert svg.startswith("<svg") and svg.count("data-node=") == 5 and 'width="1200"' in svg
    assert "flowchart LR" in D.to_mermaid(SPEC) and "m[(\"MongoDB\")]" in D.to_mermaid(SPEC)
    assert "pg -> dbz" in D.to_dot(SPEC)


def test_diagram_validation_and_consistency():
    bad = D.DiagramSpec("x", [D.Node("a", "A")], [D.Edge("a", "b")])
    assert any("unknown node" in e for e in bad.validate())
    c = D.consistency(SPEC, "We stream PostgreSQL changes with Debezium through Kafka into MongoDB.")
    assert c["not_mentioned_in_post"] == ["Sink Connector"] and not c["passed"]


def test_email_classification():
    for m in load("emails.json"):
        assert E.classify(m["subject"], m["body"]).category == m["expect"], m["id"]


def test_email_status_updates_are_idempotent_and_monotonic():
    conn = db.connect(":memory:")
    conn.execute("INSERT INTO application(company, title, status) VALUES ('Example Data Co','DRE','preparing')")
    emails = {m["id"]: m for m in load("emails.json")}
    assert E.apply_email(conn, 1, "m1", emails["m1"]["subject"], emails["m1"]["body"]) == "applied"
    assert E.apply_email(conn, 1, "m1", emails["m1"]["subject"], emails["m1"]["body"]) is None   # same email twice
    assert E.apply_email(conn, 1, "m2", emails["m2"]["subject"], emails["m2"]["body"]) == "interviewing"
    assert E.apply_email(conn, 1, "m1b", emails["m1"]["subject"], emails["m1"]["body"]) is None  # no going backwards
    assert E.apply_email(conn, 1, "m3", emails["m3"]["subject"], emails["m3"]["body"]) == "rejected"
    n = conn.execute("SELECT COUNT(*) FROM application_event").fetchone()[0]
    assert n == 3


def test_schema_invariant_confidential_never_shareable():
    import sqlite3
    import pytest
    conn = db.connect(":memory:")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO kb_item(kind,title,confidentiality,allowed_for_llm) VALUES ('note','x','confidential',1)")


def test_skill_gap_view(conn=None):
    conn = db.connect(":memory:")
    conn.execute("INSERT INTO job(source,source_job_id,fingerprint,company,title) VALUES ('m','1','f','c','t')")
    conn.executemany("INSERT INTO job_fact(job_id,fact_type,value,evidence,extractor) VALUES (1,?,?,'e','rules:v1')",
                     [("skill_required", "Kafka"), ("skill_required", "Spark")])
    conn.execute("INSERT INTO user_skill(skill, level) VALUES ('Kafka','proficient')")
    assert [r["skill"] for r in conn.execute("SELECT skill FROM v_skill_gap")] == ["Spark"]
