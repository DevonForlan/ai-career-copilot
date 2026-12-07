"""Resume tailoring from the knowledge base → DOCX/Markdown (+ optional PDF) → versioned record.

Truthfulness: bullets come only from KB records (verified/self_reported, resume-allowed); tailoring only
selects and orders — it never writes new claims. Outputs go to output/resumes/ (git-ignored).
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

from copilot import settings as S
from copilot.kb import store
from copilot.resume import render as R

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "output" / "resumes"


def header(conn) -> dict:
    h = S.get(conn, "resume_header")
    if not h.get("name"):
        r = conn.execute("SELECT title FROM kb_item WHERE kind='profile' ORDER BY id LIMIT 1").fetchone()
        h = dict(h, name=r["title"] if r else "Your Name")
    return h


def _slug(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-")[:40] or "resume"


def build(conn, job_id: int | None = None, application_id: int | None = None, label: str = "",
          out_dir: Path = OUT_DIR, pdf: bool = False) -> dict:
    master = store.master_resume(conn, header(conn))
    req, pref, title = [], [], "general"
    if job_id:
        rows = conn.execute("SELECT fact_type, value FROM job_fact WHERE job_id=?", (job_id,)).fetchall()
        req = [r["value"] for r in rows if r["fact_type"] == "skill_required"]
        pref = [r["value"] for r in rows if r["fact_type"] == "skill_preferred"]
        j = conn.execute("SELECT company, title FROM job WHERE id=?", (job_id,)).fetchone()
        title = f"{j['company']}-{j['title']}" if j else f"job{job_id}"
    t = R.tailor(master, req, pref)
    md = R.to_markdown(t)
    sha = hashlib.sha256(md.encode()).hexdigest()
    out_dir.mkdir(parents=True, exist_ok=True)
    base = out_dir / f"{_slug(title)}-{sha[:8]}"
    docx_path = str(base.with_suffix(".docx"))
    R.to_docx(t, docx_path)
    base.with_suffix(".md").write_text(md, encoding="utf-8")
    pdf_path = render_pdf(base.with_suffix(".md")) if pdf else None
    report = {"bullets": R.truthfulness_report(t), "excluded": t.excluded, "keyword_coverage": t.keyword_coverage,
              "warnings": _warnings(master, t)}
    cur = conn.execute("""INSERT INTO resume_version(application_id, job_id, label, content_md, content_sha256,
                          docx_path, pdf_path, truthfulness) VALUES (?,?,?,?,?,?,?,?)""",
                       (application_id, job_id, label or title, md, sha, docx_path, pdf_path,
                        json.dumps(report, ensure_ascii=False)))
    if application_id:
        conn.execute("UPDATE application SET resume_version=? WHERE id=?", (str(cur.lastrowid), application_id))
    return {"id": cur.lastrowid, "markdown": md, "docx_path": docx_path, "pdf_path": pdf_path, "report": report}


def _warnings(master: dict, t) -> list[str]:
    w = []
    if not master["experience"]:
        w.append("No resume-allowed experience in the knowledge base yet (import LinkedIn or add records, "
                 "then tick 'allowed for resume').")
    if not master["summary"]:
        w.append("No resume-allowed profile summary.")
    missing = [k for k, ok in t.keyword_coverage.items() if not ok]
    if missing:
        w.append("JD keywords with no supporting record (do not add them unless true): " + ", ".join(missing))
    return w


def render_pdf(md_path: Path) -> str | None:
    """Optional: pandoc + a PDF engine if installed. Absent tools => None (DOCX remains the deliverable)."""
    pandoc = shutil.which("pandoc")
    if not pandoc:
        return None
    pdf = md_path.with_suffix(".pdf")
    for engine in ("typst", "wkhtmltopdf", "xelatex"):
        if shutil.which(engine):
            r = subprocess.run([pandoc, str(md_path), "-o", str(pdf), f"--pdf-engine={engine}"],
                               capture_output=True, timeout=120)
            if r.returncode == 0 and pdf.exists():
                return str(pdf)
    return None


def versions(conn, application_id: int | None = None, job_id: int | None = None) -> list[dict]:
    sql, args = "SELECT id, application_id, job_id, label, content_sha256, docx_path, pdf_path, created_at FROM resume_version WHERE 1=1", []
    if application_id:
        sql += " AND application_id=?"; args.append(application_id)
    if job_id:
        sql += " AND job_id=?"; args.append(job_id)
    return [dict(r) for r in conn.execute(sql + " ORDER BY id DESC", args)]


def get_version(conn, vid: int) -> dict | None:
    r = conn.execute("SELECT * FROM resume_version WHERE id=?", (vid,)).fetchone()
    if not r:
        return None
    d = dict(r)
    d["truthfulness"] = json.loads(d["truthfulness"] or "{}")
    return d
