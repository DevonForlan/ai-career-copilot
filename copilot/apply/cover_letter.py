"""Cover letter + application package (resume, cover letter, checklist) — prepared locally, submitted by the user.

Truthfulness: every experience sentence is taken from a KB achievement that is resume-allowed and
verified/self_reported; each is listed in the report with its record id. JD skills the user has no record of
are listed as gaps and never claimed. No LLM by default (the letter uses personal data). If the configured
provider is LOCAL (Ollama), it may smooth wording; the result is re-checked so no new numbers/skills appear.
Nothing here submits an application or sends a message.
"""
from __future__ import annotations

import json
import re
import zipfile
from datetime import date
from pathlib import Path

from copilot.kb import store
from copilot.resume import render as R
from copilot.resume import service as RS

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "output" / "applications"


def _job(conn, job_id):
    j = conn.execute("SELECT * FROM job WHERE id=?", (job_id,)).fetchone()
    if not j:
        raise ValueError("job not found")
    facts = conn.execute("SELECT fact_type, value FROM job_fact WHERE job_id=?", (job_id,)).fetchall()
    req = [f["value"] for f in facts if f["fact_type"] == "skill_required"]
    pref = [f["value"] for f in facts if f["fact_type"] == "skill_preferred"]
    return dict(j), req, pref


def evidence_bullets(conn, wanted: list[str], limit: int = 3) -> list[dict]:
    """Resume-allowed, non-unverified achievements, ranked by how many wanted skills they mention."""
    rows = conn.execute("""SELECT a.id, a.title, a.body, a.verification, e.body AS exp FROM kb_item a
                           LEFT JOIN kb_item e ON e.id=a.parent_id
                           WHERE a.kind='achievement' AND a.allowed_for_resume=1
                             AND a.verification IN ('verified','self_reported')
                             AND a.confidentiality NOT IN ('confidential','secret')""").fetchall()
    scored = []
    for r in rows:
        text = json.loads(r["body"]).get("text") or r["title"]
        hits = [s for s in R.skills_in(text) if s in wanted]
        exp = json.loads(r["exp"]) if r["exp"] else {}
        scored.append((len(hits), {"id": f"kb:{r['id']}", "text": text, "skills": hits,
                                   "company": exp.get("company", ""), "verification": r["verification"]}))
    scored.sort(key=lambda x: -x[0])
    return [b for n, b in scored if n > 0][:limit] or [b for _, b in scored][:limit]


def draft(conn, job_id: int, header: dict | None = None, llm=None) -> dict:
    job, req, pref = _job(conn, job_id)
    have = {s["skill"] for s in store.list_skills(conn) if s["level"] in ("expert", "proficient", "working")}
    matched = [s for s in req + pref if s in have]
    gaps = [s for s in req if s not in have]
    bullets = evidence_bullets(conn, req + pref)
    header = header or RS.header(conn)
    name = header.get("name") or "[Your Name]"
    lines = [f"Dear {job['company']} Hiring Team,", "",
             f"I am applying for the {job['title']} position" + (f" ({job['location']})" if job.get("location") else "") + "."]
    if matched:
        lines.append("The role asks for " + ", ".join(matched[:5]) + ", which matches my hands-on experience.")
    lines.append("")
    if bullets:
        lines.append("Relevant examples from my work:")
        for b in bullets:
            lines.append(f"- {b['text']}")
        lines.append("")
    else:
        lines.append("[No resume-allowed achievements in the knowledge base yet — mark verified records as 'allowed for resume' first.]")
        lines.append("")
    lines += [f"I would welcome the chance to discuss how I can contribute to {job['company']}.", "",
              "Sincerely,", name]
    text = "\n".join(lines)
    provider = "template"
    if llm is not None and getattr(llm, "is_local", False) and getattr(llm, "name", "") != "mock":
        from copilot.providers.llm import LLMRequest
        smooth = llm.complete(LLMRequest("cover_letter_polish", "Polish the wording of this cover letter. Do NOT add any "
                                         "facts, numbers, skills, employers or achievements. Keep every bullet's meaning.",
                                         text, max_tokens=900, data_level="private")).text
        if not unsupported(smooth, text):
            text, provider = smooth, f"local:{llm.name}"
    report = {"job": {"id": job_id, "company": job["company"], "title": job["title"]}, "matched_skills": matched,
              "gaps_not_claimed": gaps, "evidence": bullets, "unsupported": unsupported(text, "\n".join(b["text"] for b in bullets)
                                                                                         + "\n" + job["title"] + " " + job["company"]),
              "provider": provider}
    cur = conn.execute("INSERT INTO cover_letter(job_id, text, report, provider) VALUES (?,?,?,?)",
                       (job_id, text, json.dumps(report, ensure_ascii=False), provider))
    return {"id": cur.lastrowid, "text": text, "report": report}


def unsupported(text: str, evidence: str) -> list[str]:
    """Numbers or taxonomy skills in `text` that do not appear in `evidence` (claims with no record)."""
    nums = set(re.findall(r"\d+(?:\.\d+)?%?", text)) - set(re.findall(r"\d+(?:\.\d+)?%?", evidence))
    skills = set(R.skills_in(text)) - set(R.skills_in(evidence))
    return sorted(nums) + sorted(skills)


def get(conn, letter_id: int) -> dict | None:
    r = conn.execute("SELECT * FROM cover_letter WHERE id=?", (letter_id,)).fetchone()
    if not r:
        return None
    d = dict(r)
    d["report"] = json.loads(d["report"])
    return d


def for_job(conn, job_id: int) -> list[dict]:
    return [dict(r) for r in conn.execute("SELECT id, provider, created_at FROM cover_letter WHERE job_id=? ORDER BY id DESC",
                                          (job_id,))]


def update_text(conn, letter_id: int, text: str) -> list[str]:
    row = get(conn, letter_id)
    ev = "\n".join(b["text"] for b in row["report"]["evidence"]) + "\n" + row["report"]["job"]["title"] + " " + row["report"]["job"]["company"]
    rep = dict(row["report"], unsupported=unsupported(text, ev), edited=True)
    conn.execute("UPDATE cover_letter SET text=?, report=? WHERE id=?", (text, json.dumps(rep, ensure_ascii=False), letter_id))
    return rep["unsupported"]


def package(conn, job_id: int, letter_id: int | None = None, out_dir: Path = OUT_DIR, resume_dir: Path | None = None) -> Path:
    """Folder + zip with resume (DOCX/MD), cover letter (MD/TXT) and a manual-submission checklist."""
    job, req, _ = _job(conn, job_id)
    letter = get(conn, letter_id) if letter_id else None
    if letter is None:
        d = draft(conn, job_id)
        letter = get(conn, d["id"])
    res = RS.build(conn, job_id=job_id, label=f"package {job['company']}",
                   **({"out_dir": resume_dir} if resume_dir else {}))
    slug = re.sub(r"[^A-Za-z0-9]+", "-", f"{job['company']}-{job['title']}").strip("-")[:50]
    folder = out_dir / f"{date.today().isoformat()}-{slug}"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "cover_letter.md").write_text(letter["text"], encoding="utf-8")
    (folder / "resume.md").write_text(res["markdown"], encoding="utf-8")
    Path(res["docx_path"]).replace(folder / "resume.docx") if Path(res["docx_path"]).exists() else None
    rep = letter["report"]
    checklist = [f"# 應徵包：{job['company']} — {job['title']}", "",
                 f"- 職缺連結：{job.get('url') or '(無)'}",
                 "- **由你本人在公司網站手動提交**；本系統不會自動投遞或發送任何訊息。", "",
                 "## 提交前檢查", "- [ ] 履歷每一條都看過，數字與事實正確（見 resume 版本的真實性報告）",
                 "- [ ] 求職信內容正確；未宣稱沒有紀錄的技能",
                 f"- [ ] 不宣稱的缺口技能：{', '.join(rep['gaps_not_claimed']) or '無'}",
                 f"- [ ] 求職信中無依據的數字/技能：{', '.join(rep['unsupported']) or '無'}",
                 "- [ ] 簽證/工作許可問題依實際狀況回答（系統不代答）", "- [ ] 提交後到「應徵紀錄」把狀態改為 applied", ""]
    (folder / "CHECKLIST.md").write_text("\n".join(checklist), encoding="utf-8")
    zpath = folder.with_suffix(".zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in folder.iterdir():
            z.write(f, f"{folder.name}/{f.name}")
    return zpath
