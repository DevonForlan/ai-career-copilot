"""Dashboard routes via TestClient: every page renders, security gates hold, main flows work end-to-end."""
import warnings
from urllib.parse import unquote

import pytest

warnings.filterwarnings("ignore", category=DeprecationWarning)
from fastapi.testclient import TestClient  # noqa: E402

from copilot.web.app import create_app  # noqa: E402

PAGES = ["/", "/kb", "/kb/new", "/kb/import", "/jobs", "/content", "/apps", "/resumes", "/outbox", "/settings", "/healthz"]


@pytest.fixture
def client(tmp_path, private_dir, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)        # Downloads scan → empty temp folder
    return TestClient(create_app(tmp_path / "data" / "copilot.db"))


@pytest.mark.parametrize("url", PAGES)
def test_pages_render(client, url):
    assert client.get(url).status_code == 200


def test_foreign_host_rejected(client):
    assert client.get("/", headers={"host": "evil.example"}).status_code == 403


def test_cross_origin_post_rejected(client):
    r = client.post("/kb/save", data={"kind": "note", "title": "x"}, headers={"origin": "https://evil.example"})
    assert r.status_code == 403
    assert client.post("/kb/save", data={"kind": "note", "title": "x"}, headers={"origin": "http://127.0.0.1:8000"},
                       follow_redirects=False).status_code == 303


def test_kb_crud(client):
    r = client.post("/kb/save", data={"kind": "experience", "title": "DBA — Example", "body": '{"company":"Example"}',
                                      "verification": "verified", "allowed_for_resume": "true"})
    assert r.status_code == 200 and "已儲存" in unquote(str(r.url))
    assert "DBA — Example" in client.get("/kb").text
    bad = client.post("/kb/save", data={"kind": "note", "title": "x", "body": "{not json"})
    assert "不是有效的 JSON" in unquote(str(bad.url))


def test_linkedin_upload_import(client, tmp_path):
    from tests.test_platform import synthetic_export
    zp = synthetic_export(tmp_path / "Complete_LinkedInDataExport_9.zip")
    with open(zp, "rb") as f:
        r = client.post("/kb/import/upload", files={"file": (zp.name, f, "application/zip")})
    assert "已匯入" in unquote(str(r.url))
    page = client.get("/kb/import").text
    assert "Connections.csv 欄位結構" in page and "Birth Date" in page        # field check is displayed


def test_downloads_scan_lists_archive(client, tmp_path):
    from tests.test_platform import synthetic_export
    (tmp_path / "Downloads").mkdir()
    synthetic_export(tmp_path / "Downloads" / "Complete_LinkedInDataExport_10.zip")
    assert "Complete_LinkedInDataExport_10.zip" in client.get("/kb/import").text


def test_content_flow_and_dry_run(client):
    client.post("/content/new", data={"topic": "Change streams"})
    client.post("/content/1/source", data={"text": "Change streams allow applications to access real-time data changes "
                                                   "without the complexity of tailing the oplog. Resume tokens let a consumer continue after an interruption."})
    for step in ("research", "draft", "review"):
        r = client.post(f"/content/1/{step}")
        assert "err=" not in str(r.url), r.url
    page = client.get("/content/1").text
    assert "MOCK" in page
    client.post("/content/1/approve", data={"acknowledge": "true"})
    assert "複製文字" in client.get("/content/1").text
    dry = client.post("/content/1/dryrun").text
    assert "DRY RUN" in dry and "&lt;redacted&gt;" in dry
    assert "立即發布" not in client.get("/content/1").text                # no token → no live button


def test_visual_preview(client):
    assert "<svg" in client.post("/visual/preview", data={"dsl_src": "a[App](source) -> b[DB](store)"}).text
    assert "cannot parse" in client.post("/visual/preview", data={"dsl_src": "%%%"}).text


def test_job_app_resume_flow(client):
    r = client.post("/jobs/manual", data={"company": "Acme", "title": "MongoDB DBA", "location": "Singapore",
                                          "description": "Requirements: MongoDB and Python."})
    assert "/jobs/1" in str(r.url)
    assert client.post("/jobs/1/triage", data={"triage": "shortlisted"}, headers={"hx-request": "true"}).text.count("shortlisted")
    r = client.post("/apps/from-job/1")
    assert "/apps/1" in str(r.url)
    res = client.post("/apps/1/email", data={"subject": "Interview invitation", "body": "We would like to schedule an interview."}).text
    assert "interviewing" in res and "套用：" in res
    r = client.post("/resume/build", data={"job_id": "1", "application_id": "1"})
    assert "/resumes/1" in str(r.url)
    assert client.get("/resumes/1/download/docx").status_code == 200
    assert client.get("/resumes/1/download/md").text.startswith("#")


def test_settings_save(client):
    r = client.post("/settings/preferences", data={"target_countries": "Singapore, Japan", "target_titles": "DBA",
                                                   "exclude_title_keywords": "Intern", "remote_ok": "true", "min_score_dashboard": "60"})
    assert "已儲存" in unquote(str(r.url))
    page = client.get("/settings").text
    assert "Singapore, Japan" in page and "尚未確認" not in page
    client.post("/settings/secret", data={"name": "anthropic_api_key", "value": "sk-ant-xyz-1234567890"})
    page = client.get("/settings").text
    assert "sk-ant-xyz" not in page and "pill good" in page                  # status only, never the value
    assert client.post("/settings/secret", data={"name": "not_a_key", "value": "x"}).url.params.get("err")
    r = client.post("/settings/backup")
    assert "已寫入備份" in unquote(str(r.url))


# ---------------------------------------------------------------- round 4 pages

@pytest.mark.parametrize("url", ["/ops", "/kb/dedupe", "/resume/master", "/content/ideas", "/tasks/nope"])
def test_round4_pages_render(client, url):
    assert client.get(url).status_code == 200


def test_ops_labels_never_claim_linkedin_real_without_token(client):
    html = client.get("/ops").text
    assert "未授權" in html and "MOCK" in html


def test_one_click_pipeline_runs_in_background_with_mock(client, tmp_path, monkeypatch):
    import time
    from copilot import db, settings
    from copilot.content import discovery as D
    from copilot.web import r4
    c = db.connect(tmp_path / "data" / "copilot.db")
    p = settings.get(c, "providers"); p["content_llm"] = "mock"; settings.put(c, "providers", p); c.commit(); c.close()
    monkeypatch.setattr(D, "discover", lambda *a, **k: {"keywords": [], "candidates": 0, "picked": [], "errors": [],
                                                        "independence": {"independent_orgs": 0, "warning": "x"}})
    r = client.post("/content/auto", data={"topic": "Hybrid search"}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("/tasks/")
    jid = r.headers["location"].split("/tasks/")[1].split("?")[0]
    for _ in range(50):
        if r4.JOBS[jid]["state"] != "running":
            break
        time.sleep(0.05)
    job = r4.JOBS[jid]
    assert job["state"] == "failed" and "no usable public sources" in job["error"]   # honest failure, retry offered
    assert "重試" in client.get(f"/tasks/{jid}/panel").text
    assert client.post("/content/auto", data={"topic": ""}, follow_redirects=False).status_code == 303
