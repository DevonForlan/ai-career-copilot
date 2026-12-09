"""Master Resume drafts (EN + ZH), skill matrix, evidence table and overlap-aware years — all LOCAL, no LLM.

Built from active (non-merged) KB records. Everything stays `unverified` until the user reviews it: the drafts are
working documents for review, not a confirmed resume, and they are written to private/ (git-ignored).
The ZH draft uses the Chinese twin of a record when de-duplication merged one into it; otherwise the English text is
kept and marked (no machine translation of private data — external LLMs are not allowed for it).
Outputs: DOCX (python-docx), PDF (headless Edge print of a plain HTML version), and an ATS parse check with four
independent text extractors (python-docx, docx2txt, pypdf, pdfminer.six).
"""
from __future__ import annotations

import html
import json
import re
from datetime import date
from pathlib import Path

INTERN_RX = re.compile(r"intern|實習|工讀|trainee|part[- ]time|兼職", re.I)
PRESENT_RX = re.compile(r"present|now|current|至今|迄今|現在|目前", re.I)
MONTHS = {m: i + 1 for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"))}


def parse_ym(s: str | None, today: date | None = None) -> tuple[int, int] | None:
    if not s:
        return None
    s = s.strip()
    today = today or date.today()
    if PRESENT_RX.search(s):
        return today.year, today.month
    m = re.search(r"((?:19|20)\d{2})\s*[./\-年]\s*(\d{1,2})", s)
    if m and 1 <= int(m.group(2)) <= 12:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r"([A-Za-z]{3})[a-z]*\.?\s+((?:19|20)\d{2})", s)
    if m and m.group(1).lower() in MONTHS:
        return int(m.group(2)), MONTHS[m.group(1).lower()]
    m = re.search(r"((?:19|20)\d{2})", s)
    return (int(m.group(1)), 1) if m else None


def _months(a: tuple[int, int]) -> int:
    return a[0] * 12 + a[1] - 1


def union_months(intervals: list[tuple[int, int]]) -> int:
    """Total months covered, counting overlapping periods once. Intervals are [start, end] month indexes inclusive."""
    total, cur = 0, None
    for s, e in sorted(intervals):
        if cur is None or s > cur[1] + 1:
            if cur:
                total += cur[1] - cur[0] + 1
            cur = [s, e]
        else:
            cur[1] = max(cur[1], e)
    if cur:
        total += cur[1] - cur[0] + 1
    return total


def _active(conn, kind: str) -> list[dict]:
    return [dict(r, body=json.loads(r["body"] or "{}")) for r in conn.execute(
        "SELECT * FROM kb_item WHERE kind=? AND merged_into IS NULL AND confidentiality NOT IN ('confidential','secret') "
        "ORDER BY COALESCE(json_extract(body,'$.start'),'') DESC, id", (kind,))]


def years(conn, today: date | None = None) -> dict:
    full, intern, skipped, rows = [], [], [], []
    for e in _active(conn, "experience"):
        b = e["body"]
        s, en = parse_ym(b.get("start")), parse_ym(b.get("end") or "present", today) if b.get("start") else None
        label = f"{b.get('title') or e['title']}"
        if not s or not en or _months(en) < _months(s):
            skipped.append({"id": e["id"], "reason": "no parseable start/end date"})
            continue
        kind = "internship/part-time" if INTERN_RX.search(label + " " + json.dumps(b.get("header_lines", []), ensure_ascii=False)) else "full-time"
        (intern if kind != "full-time" else full).append((_months(s), _months(en)))
        rows.append({"id": e["id"], "type": kind, "months": _months(en) - _months(s) + 1})
    naive = sum(r["months"] for r in rows if r["type"] == "full-time")
    ft = union_months(full)
    return {"full_time_years": round(ft / 12, 1), "internship_years": round(union_months(intern) / 12, 1),
            "naive_sum_years": round(naive / 12, 1), "overlap_months_removed": naive - ft,
            "experiences_counted": len(rows), "experiences_skipped": skipped, "rows": rows,
            "note": "computed from unverified records; overlapping periods counted once; internships separate"}


def skill_matrix(conn) -> list[dict]:
    texts = [(i["id"], i["kind"], (i["title"] + " " + json.dumps(i["body"], ensure_ascii=False)).lower())
             for k in ("experience", "achievement", "project", "education") for i in _active(conn, k)]
    out = []
    for r in conn.execute("SELECT * FROM user_skill ORDER BY skill"):
        term = r["skill"].lower().split(" / ")[0]
        hits = [t for t in texts if re.search(r"(?<![a-z])" + re.escape(term) + r"(?![a-z])", t[2])]
        out.append({"skill": r["skill"], "level": r["level"], "years": r["years"], "evidence_records": len(hits),
                    "evidence_ids": [h[0] for h in hits][:8],
                    "status": "needs evidence" if not hits else "has record evidence (unverified)"})
    return out


def evidence_table(conn) -> list[dict]:
    rows = []
    for e in _active(conn, "experience"):
        b = e["body"]
        ach = conn.execute("""SELECT COUNT(*), SUM(verification='verified'), SUM(allowed_for_resume) FROM kb_item
                              WHERE kind='achievement' AND merged_into IS NULL AND
                              (parent_id=? OR parent_id IN (SELECT id FROM kb_item WHERE merged_into=?))""",
                           (e["id"], e["id"])).fetchone()
        twins = conn.execute("SELECT COUNT(*) FROM kb_item WHERE merged_into=?", (e["id"],)).fetchone()[0]
        rows.append({"id": e["id"], "title": b.get("title") or e["title"], "company": b.get("company", ""),
                     "dates": f"{b.get('start', '')} – {b.get('end') or ('present' if b.get('start') else '')}",
                     "achievements": ach[0], "verified_achievements": ach[1] or 0, "allowed_for_resume": ach[2] or 0,
                     "verification": e["verification"], "merged_duplicates": twins, "evidence_source": e["evidence_source"]})
    return rows


def _is_cjk(s: str) -> bool:
    return len(re.findall(r"[一-鿿]", s or "")) > len(s or "") * 0.15


def _zh_twin(conn, item_id: int) -> dict | None:
    for r in conn.execute("SELECT * FROM kb_item WHERE merged_into=?", (item_id,)):
        if _is_cjk(r["title"] + r["body"]):
            return dict(r, body=json.loads(r["body"] or "{}"))
    return None


def _bullets(conn, exp_id: int) -> list[dict]:
    return [dict(r, body=json.loads(r["body"] or "{}")) for r in conn.execute(
        """SELECT * FROM kb_item WHERE kind='achievement' AND merged_into IS NULL AND
           (parent_id=? OR parent_id IN (SELECT id FROM kb_item WHERE merged_into=?)) ORDER BY id""", (exp_id, exp_id))]


def draft(conn, lang: str, header: dict) -> dict:
    """Structured master draft. lang = 'en' | 'zh'."""
    zh = lang == "zh"
    sections = {"summary": "摘要" if zh else "Summary", "experience": "工作經歷" if zh else "Experience",
                "projects": "專案" if zh else "Projects", "education": "學歷" if zh else "Education",
                "skills": "技能" if zh else "Skills"}
    exp = []
    for e in _active(conn, "experience"):
        src = (_zh_twin(conn, e["id"]) or e) if zh else e
        b = src["body"]
        bullets = []
        for a in _bullets(conn, e["id"]):
            t = (_zh_twin(conn, a["id"]) or a) if zh else a
            txt = t["body"].get("text") or t["title"]
            bullets.append(txt + (" （僅英文，待翻譯）" if zh and not _is_cjk(txt) else ""))
        exp.append({"title": b.get("title") or src["title"], "company": b.get("company", ""),
                    "dates": f"{b.get('start', '')} – {b.get('end') or ('至今' if zh else 'Present')}" if b.get("start") else "",
                    "bullets": bullets})
    proj = [{"title": p["title"], "bullets": p["body"].get("bullets", [])[:4]} for p in _active(conn, "project")]
    edu = [e["title"] for e in _active(conn, "education")]
    skills = [r["skill"] for r in conn.execute("SELECT skill FROM user_skill ORDER BY skill")]
    y = years(conn)
    summary = (f"{y['full_time_years']} 年全職經驗（未驗證草稿，請改寫）" if zh else
               f"{y['full_time_years']} years of full-time experience (unverified draft summary — rewrite before use)")
    return {"lang": lang, "header": header, "sections": sections, "summary": summary, "experience": exp,
            "projects": proj, "education": edu, "skills": skills}


def to_markdown(d: dict) -> str:
    s, h = d["sections"], d["header"]
    out = [f"# {h.get('name') or 'YOUR NAME'}", " | ".join(x for x in (h.get("location"), h.get("email"), h.get("linkedin")) if x),
           "", f"## {s['summary']}", d["summary"], "", f"## {s['experience']}"]
    for r in d["experience"]:
        out.append(f"### {r['title']}{' — ' + r['company'] if r['company'] else ''}" + (f" ({r['dates']})" if r["dates"] else ""))
        out += [f"- {b}" for b in r["bullets"]] + [""]
    if d["projects"]:
        out.append(f"## {s['projects']}")
        for p in d["projects"]:
            out.append(f"### {p['title']}")
            out += [f"- {b}" for b in p["bullets"]] + [""]
    if d["education"]:
        out += [f"## {s['education']}"] + [f"- {e}" for e in d["education"]] + [""]
    out += [f"## {s['skills']}", ", ".join(d["skills"])]
    return "\n".join(out) + "\n"


def to_html(d: dict) -> str:
    lines = []
    for ln in to_markdown(d).splitlines():
        e = html.escape(ln)
        if ln.startswith("### "):
            lines.append(f"<h3>{e[4:]}</h3>")
        elif ln.startswith("## "):
            lines.append(f"<h2>{e[3:]}</h2>")
        elif ln.startswith("# "):
            lines.append(f"<h1>{e[2:]}</h1>")
        elif ln.startswith("- "):
            lines.append(f"<ul><li>{e[2:]}</li></ul>")
        elif ln.strip():
            lines.append(f"<p>{e}</p>")
    # PMingLiU for Chinese: with Microsoft JhengHei, Edge's PDF maps e.g. 工/至/小 to Kangxi-radical code points
    # (U+2F2F...), so ATS text extraction reads "⼯作" (measured in round 4 with pypdf and pdfminer.six).
    font = "'PMingLiU','MingLiU',serif" if d["lang"] == "zh" else "Calibri,Arial,'PMingLiU',sans-serif"
    css = ("body{font-family:" + font + ";font-size:10.5pt;margin:18mm;color:#000;"
           "font-variant-ligatures:none;font-feature-settings:'liga' 0,'clig' 0}"
           "h1{font-size:18pt;margin:0}h2{font-size:12pt;border-bottom:1px solid #000;margin:12px 0 4px}"
           "h3{font-size:10.5pt;margin:8px 0 2px}ul{margin:0 0 0 18px;padding:0}p{margin:2px 0}")
    return f"<!doctype html><html lang='{'zh-Hant' if d['lang'] == 'zh' else 'en'}'><head><meta charset='utf-8'><style>{css}</style></head><body>{''.join(lines)}</body></html>"


def to_docx(d: dict, path: Path) -> Path:
    from docx import Document
    from docx.shared import Pt
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Calibri", Pt(10.5)
    if d["lang"] == "zh":
        from docx.oxml.ns import qn
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "PMingLiU")
    s, h = d["sections"], d["header"]
    doc.add_heading(h.get("name") or "YOUR NAME", level=0)
    contact = " | ".join(x for x in (h.get("location"), h.get("email"), h.get("linkedin")) if x)
    if contact:
        doc.add_paragraph(contact)
    doc.add_heading(s["summary"], level=1)
    doc.add_paragraph(d["summary"])
    doc.add_heading(s["experience"], level=1)
    for r in d["experience"]:
        p = doc.add_paragraph()
        p.add_run(f"{r['title']}{' — ' + r['company'] if r['company'] else ''}").bold = True
        if r["dates"]:
            p.add_run(f"    {r['dates']}")
        for b in r["bullets"]:
            doc.add_paragraph(b, style="List Bullet")
    if d["projects"]:
        doc.add_heading(s["projects"], level=1)
        for pr in d["projects"]:
            doc.add_paragraph().add_run(pr["title"]).bold = True
            for b in pr["bullets"]:
                doc.add_paragraph(b, style="List Bullet")
    if d["education"]:
        doc.add_heading(s["education"], level=1)
        for e in d["education"]:
            doc.add_paragraph(e, style="List Bullet")
    doc.add_heading(s["skills"], level=1)
    doc.add_paragraph(", ".join(d["skills"]))
    doc.save(str(path))
    return path


# ---------------------------------------------------------------- ATS parse check (T-07)

def _norm(s: str) -> str:
    return re.sub(r"\s+", "", s or "").lower()


def extract_all(docx_path: Path | None, pdf_path: Path | None) -> dict[str, str]:
    out = {}
    if docx_path and docx_path.exists():
        from docx import Document
        out["python-docx"] = "\n".join(p.text for p in Document(str(docx_path)).paragraphs)
        import docx2txt
        out["docx2txt"] = docx2txt.process(str(docx_path))
    if pdf_path and pdf_path.exists():
        from pypdf import PdfReader
        out["pypdf"] = "\n".join((p.extract_text() or "") for p in PdfReader(str(pdf_path)).pages)
        from pdfminer.high_level import extract_text
        out["pdfminer.six"] = extract_text(str(pdf_path))
    return out


def ats_check(d: dict, texts: dict[str, str]) -> dict:
    """Recall of what an ATS must find: section headings, titles/companies, dates, bullets, skills; plus order."""
    expect = {"headings": [v for k, v in d["sections"].items() if k in ("summary", "experience", "skills")
                           or (k == "education" and d["education"]) or (k == "projects" and d["projects"])],
              "titles": [r["title"] for r in d["experience"]], "companies": [r["company"] for r in d["experience"] if r["company"]],
              "dates": [x for r in d["experience"] for x in re.findall(r"(?:19|20)\d{2}[./\-]\d{1,2}", r["dates"])],
              "bullets": [b[:40] for r in d["experience"] for b in r["bullets"]], "skills": d["skills"]}
    res = {}
    for parser, text in texts.items():
        t = _norm(text)
        rec = {k: (sum(_norm(x) in t for x in v) / len(v) if v else 1.0) for k, v in expect.items()}
        first = [t.find(_norm(h)) for h in (d["sections"]["experience"], d["sections"]["skills"])]
        rec["order_ok"] = 1.0 if -1 not in first and first[0] < first[1] else 0.0
        rec["chars"] = len(text)
        rec["lookalike_chars"] = len(re.findall(r"[\u2e80-\u2fdf\uf900-\ufaff\ufb00-\ufb06]", text))   # radicals, compat ideographs, ligatures
        rec["no_lookalikes"] = 1.0 if rec["lookalike_chars"] == 0 else 0.0
        rec["passed"] = all(v >= 0.95 for k, v in rec.items() if k not in ("chars", "lookalike_chars"))
        res[parser] = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in rec.items()}
    return {"parsers": res, "expected_counts": {k: len(v) for k, v in expect.items()},
            "passed": bool(res) and all(r["passed"] for r in res.values()),
            "method": "text-extraction recall with 4 open-source parsers (not a commercial ATS)"}


def build(conn, out_dir: Path, header: dict, pdf: bool = True) -> dict:
    """Write master_{en,zh}.{md,docx,pdf}, skill_matrix.json, evidence_table.json, years.json, ats_report.json."""
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {"years": years(conn), "skills": len(skill_matrix(conn)), "experiences": 0, "ats": {}}
    (out_dir / "skill_matrix.json").write_text(json.dumps(skill_matrix(conn), ensure_ascii=False, indent=1), encoding="utf-8")
    (out_dir / "evidence_table.json").write_text(json.dumps(evidence_table(conn), ensure_ascii=False, indent=1), encoding="utf-8")
    (out_dir / "years.json").write_text(json.dumps(report["years"], ensure_ascii=False, indent=1), encoding="utf-8")
    for lang in ("en", "zh"):
        d = draft(conn, lang, header)
        report["experiences"] = len(d["experience"])
        (out_dir / f"master_{lang}.md").write_text(to_markdown(d), encoding="utf-8")
        docx = to_docx(d, out_dir / f"master_{lang}.docx")
        pdf_path = None
        if pdf:
            from copilot.content.pipeline import html_to_pdf
            h = out_dir / f"master_{lang}.html"
            h.write_text(to_html(d), encoding="utf-8")
            try:
                pdf_path = html_to_pdf(h, out_dir / f"master_{lang}.pdf")
            except Exception as e:  # noqa: BLE001
                report.setdefault("errors", []).append(f"pdf {lang}: {e}")
        report["ats"][lang] = ats_check(d, extract_all(docx, pdf_path))
    (out_dir / "ats_report.json").write_text(json.dumps(report["ats"], ensure_ascii=False, indent=1), encoding="utf-8")
    return report
