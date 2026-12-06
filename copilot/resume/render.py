"""Resume tailoring + DOCX rendering + truthfulness report.

Tailoring here SELECTS and ORDERS verified bullets; it does not invent text. If an LLM is later
used to rephrase a bullet, `check_rewrite` must pass: the rewrite may not introduce numbers or
skills absent from the source record.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from copilot.jobs.parse import SKILLS, _SKILL_RX


@dataclass
class Bullet:
    record_id: str
    text: str
    skills: list[str]
    verification: str
    allowed_for_resume: bool


@dataclass
class TailoredResume:
    header: dict
    summary: str
    experience: list[dict]                 # [{company, title, dates, bullets: [Bullet]}]
    skills: list[str]
    certifications: list[str]
    excluded: list[dict] = field(default_factory=list)   # bullets dropped + why
    keyword_coverage: dict = field(default_factory=dict)


def skills_in(text: str) -> list[str]:
    return [k for k, rx in _SKILL_RX.items() if rx.search(text)]


def tailor(master: dict, jd_skills_required: list[str], jd_skills_preferred: list[str],
           max_bullets_per_role: int = 5) -> TailoredResume:
    want = {s: 2.0 for s in jd_skills_required} | {s: 1.0 for s in jd_skills_preferred if s not in jd_skills_required}
    experience, excluded = [], []
    for role in master["experience"]:
        scored = []
        for b in role["bullets"]:
            bullet = Bullet(b["id"], b["text"], skills_in(b["text"]), b.get("verification", "unverified"),
                            bool(b.get("allowed_for_resume")))
            if not bullet.allowed_for_resume:
                excluded.append({"record_id": bullet.record_id, "reason": "not allowed for resume (confidential)"})
                continue
            if bullet.verification not in ("verified", "self_reported"):
                excluded.append({"record_id": bullet.record_id, "reason": f"verification={bullet.verification}"})
                continue
            score = sum(want.get(s, 0) for s in bullet.skills) + (0.5 if re.search(r"\d", bullet.text) else 0)
            scored.append((score, bullet))
        scored.sort(key=lambda t: -t[0])
        keep = [b for _, b in scored[:max_bullets_per_role]]
        for _, b in scored[max_bullets_per_role:]:
            excluded.append({"record_id": b.record_id, "reason": "lower relevance for this JD"})
        experience.append({k: role[k] for k in ("company", "title", "dates")} | {"bullets": keep})
    user_skills = master["skills"]
    ordered = sorted(user_skills, key=lambda s: -want.get(s, 0))
    all_text = " ".join(b.text for r in experience for b in r["bullets"]) + " " + " ".join(ordered)
    present = set(skills_in(all_text)) | set(ordered)
    coverage = {s: (s in present) for s in want}
    return TailoredResume(master["header"], master["summary"], experience, ordered,
                          master.get("certifications", []), excluded, coverage)


def truthfulness_report(t: TailoredResume) -> list[dict]:
    return [{"bullet": b.text, "record_id": b.record_id, "verification": b.verification}
            for r in t.experience for b in r["bullets"]]


_NUM = re.compile(r"\d+(?:[.,]\d+)?%?")


def check_rewrite(original: str, rewritten: str) -> list[str]:
    """Problems introduced by a rewrite: new numbers or new skills not supported by the original."""
    problems = []
    new_nums = set(_NUM.findall(rewritten)) - set(_NUM.findall(original))
    if new_nums:
        problems.append(f"new numbers: {sorted(new_nums)}")
    new_skills = set(skills_in(rewritten)) - set(skills_in(original))
    if new_skills:
        problems.append(f"new skills: {sorted(new_skills)}")
    return problems


def to_docx(t: TailoredResume, path: str) -> None:
    """ATS-friendly: single column, standard headings, real text (no tables/text boxes/images)."""
    from docx import Document
    from docx.shared import Pt

    doc = Document()
    style = doc.styles["Normal"]
    style.font.name, style.font.size = "Calibri", Pt(10.5)
    h = t.header
    doc.add_heading(h["name"], level=0)
    doc.add_paragraph(" | ".join(x for x in (h.get("location"), h.get("email"), h.get("linkedin"), h.get("github")) if x))
    doc.add_heading("Summary", level=1)
    doc.add_paragraph(t.summary)
    doc.add_heading("Experience", level=1)
    for r in t.experience:
        p = doc.add_paragraph()
        p.add_run(f"{r['title']} — {r['company']}").bold = True
        p.add_run(f"    {r['dates']}")
        for b in r["bullets"]:
            doc.add_paragraph(b.text, style="List Bullet")
    doc.add_heading("Skills", level=1)
    doc.add_paragraph(", ".join(t.skills))
    if t.certifications:
        doc.add_heading("Certifications", level=1)
        for c in t.certifications:
            doc.add_paragraph(c, style="List Bullet")
    doc.save(path)


def to_markdown(t: TailoredResume) -> str:
    h = t.header
    out = [f"# {h['name']}", " | ".join(x for x in (h.get("location"), h.get("email"), h.get("linkedin")) if x), "",
           "## Summary", t.summary, "", "## Experience"]
    for r in t.experience:
        out.append(f"### {r['title']} — {r['company']} ({r['dates']})")
        out += [f"- {b.text}" for b in r["bullets"]]
        out.append("")
    out += ["## Skills", ", ".join(t.skills)]
    if t.certifications:
        out += ["", "## Certifications"] + [f"- {c}" for c in t.certifications]
    return "\n".join(out) + "\n"


assert SKILLS  # taxonomy shared with JD parsing so resume keywords and JD keywords use one vocabulary
