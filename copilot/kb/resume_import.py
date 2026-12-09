"""Import the user's existing resumes (DOCX / PDF / TXT / MD) into the knowledge base — locally only.

Privacy (SECURITY_DESIGN, org policy): resume text is personal data. It is parsed on this machine, stored in
the local SQLite KB, and never sent to any LLM or service. Every imported record is `unverified`,
`private`, not allowed for resume/public/LLM until the user reviews it. Records that contain a denylist
term are stored as `confidential` (which the DB CHECK makes unshareable).

Parsing is heuristic (headings → sections → dated entries → bullets). The import report contains only
counts and section names, never the text, so it can be shown or logged safely.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from dataclasses import asdict, dataclass, field
from pathlib import Path

from copilot import settings as S
from copilot.content.guards import scan_confidential
from copilot.jobs.parse import _SKILL_RX
from copilot.kb import store

ROOT = Path(__file__).resolve().parents[2]
STAGE_DIR = ROOT / "private" / "resumes"
SUPPORTED = {".docx", ".pdf", ".txt", ".md"}

SECTION_ALIASES = {
    "summary": ["summary", "profile", "about", "about me", "professional summary", "career summary", "objective",
                "自傳", "簡介", "個人簡介", "摘要", "關於我", "個人摘要"],
    "experience": ["experience", "work experience", "professional experience", "employment", "employment history",
                   "work history", "工作經歷", "工作經驗", "經歷", "職涯經歷"],
    "projects": ["projects", "project experience", "key projects", "selected projects", "專案", "專案經驗", "專案經歷",
                 "主要專案"],
    "education": ["education", "學歷", "教育背景", "教育"],
    "skills": ["skills", "technical skills", "core skills", "skill", "core competencies", "tech stack",
               "技能", "專業技能", "技術能力", "技術棧"],
    "certifications": ["certifications", "certification", "certificates", "licenses", "licenses & certifications",
                       "證照", "證書", "專業證照", "認證"],
    "languages": ["languages", "language", "語言", "語言能力"],
    "awards": ["awards", "honors", "achievements", "awards & honors", "獎項", "榮譽", "得獎"],
}
_ALIAS = {a: k for k, v in SECTION_ALIASES.items() for a in v}

_MON = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
_DATE = rf"(?:(?:{_MON}\s+)?(?:19|20)\d{{2}}(?:\s*[./\-年]\s*\d{{1,2}}\s*月?)?)"
_END = rf"(?:{_DATE}|present|now|current|today|迄今|至今|現在|目前)"
DATE_RANGE = re.compile(rf"({_DATE})\s*(?:-|–|—|~|～|to|至|到)\s*({_END})", re.I)
BULLET = re.compile(r"^\s*(?:[•\-\*·●▪◦‣■□➢►✓]|\d{1,2}[.)、])\s*")
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


@dataclass
class Entry:
    header: list[str] = field(default_factory=list)
    start: str = ""
    end: str = ""
    bullets: list[str] = field(default_factory=list)


@dataclass
class ResumeReport:
    file_name: str
    sha256: str
    chars: int = 0
    sections: dict = field(default_factory=dict)      # section -> {"entries": n, "lines": n}
    created: int = 0
    duplicates: int = 0
    confidential: int = 0
    skills_suggested: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    ocr: dict | None = None

    def to_dict(self):
        return asdict(self)


# ---------------------------------------------------------------- text extraction

def extract_text(path: Path) -> str:
    ext = path.suffix.lower()
    if ext == ".docx":
        import docx
        d = docx.Document(str(path))
        lines = []
        for p in d.paragraphs:
            t = p.text.strip()
            if not t:
                continue
            style = (p.style.name or "").lower() if p.style is not None else ""
            if style.startswith("list") and not BULLET.match(t):
                t = "• " + t
            lines.append(t)
        for table in d.tables:                       # many resume templates lay sections out in tables
            for row in table.rows:
                seen = set()
                for cell in row.cells:
                    t = cell.text.strip()
                    if t and t not in seen:
                        seen.add(t)
                        lines.extend(x.strip() for x in t.splitlines() if x.strip())
        return "\n".join(lines)
    if ext == ".pdf":
        from pypdf import PdfReader
        return "\n".join((pg.extract_text() or "") for pg in PdfReader(str(path)).pages)
    if ext in (".txt", ".md"):
        return path.read_text(encoding="utf-8", errors="replace")
    raise ValueError(f"unsupported file type: {ext}")


# ---------------------------------------------------------------- structure

# keyword -> section, checked in order, for short heading-looking lines that are not exact aliases
_HEAD_KW = [("experience", r"experience|employment|work history|經歷|經驗"), ("projects", r"project|專案"),
            ("education", r"education|學歷|教育"), ("certifications", r"certif|licen|證照|認證"),
            ("skills", r"skill|competenc|expertise|tech stack|技能|技術"), ("summary", r"summary|profile|about|摘要|簡介|自傳"),
            ("languages", r"language|語言"), ("awards", r"award|honou?r|獎|榮譽")]


def _heading(line: str) -> str | None:
    if BULLET.match(line) or re.search(r"\d", line):
        return None
    for part in re.split(r"\s+/\s+|\s*｜\s*", line):        # bilingual headings: "PROFESSIONAL SUMMARY / 專業摘要"
        s = re.sub(r"[#*_:：|\s]+$", "", re.sub(r"^[#*_\s]+", "", part)).strip()
        if not s or len(s) > 40:
            continue
        if s.lower() in _ALIAS:
            return _ALIAS[s.lower()]
        cjk = len(re.findall(r"[一-鿿]", s))
        looks_heading = (s.isupper() and len(s.split()) <= 5) or (cjk and len(s) <= 12 and not re.search(r"[。，、；.,;]", s))
        if looks_heading:
            for sec, rx in _HEAD_KW:
                if re.search(rx, s, re.I):
                    return sec
    return None


def _norm_date(s: str) -> str:
    s = (s or "").strip().lower()
    if not s:
        return ""
    if re.fullmatch(r"present|now|current|today|迄今|至今|現在|目前", s):
        return ""
    y = re.search(r"(19|20)\d{2}", s)
    if not y:
        return ""
    year = y.group(0)
    m = re.search(rf"\b({_MON})", s)
    if m:
        return f"{year}-{MONTHS[m.group(1)[:3]]:02d}"
    mm = re.search(r"(?:19|20)\d{2}\s*[./\-年]\s*(\d{1,2})", s)
    return f"{year}-{int(mm.group(1)):02d}" if mm and 1 <= int(mm.group(1)) <= 12 else year


def split_sections(text: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {"_preamble": []}
    cur = "_preamble"
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        h = _heading(line)
        if h:
            cur = h
            out.setdefault(cur, [])
            continue
        out.setdefault(cur, []).append(line)
    return out


def entries(lines: list[str]) -> list[Entry]:
    res: list[Entry] = []
    cur: Entry | None = None
    pending_header: list[str] = []
    for line in lines:
        is_bullet = bool(BULLET.match(line))
        m = DATE_RANGE.search(line)
        if m and not is_bullet:
            cur = Entry(header=pending_header + [line], start=_norm_date(m.group(1)), end=_norm_date(m.group(2)))
            pending_header = []
            res.append(cur)
            continue
        if is_bullet:
            text = BULLET.sub("", line).strip()
            if cur is None:
                cur = Entry(header=pending_header or ["(untitled)"])
                pending_header = []
                res.append(cur)
            if text:
                cur.bullets.append(text)
            continue
        # plain line: a header line for the next entry, a continuation of the last bullet, or a header part
        if cur is not None and cur.bullets and len(line) > 60:
            cur.bullets[-1] += " " + line
        elif cur is not None and not cur.bullets and len(cur.header) < 3:
            cur.header.append(line)
        else:
            pending_header.append(line)
            pending_header = pending_header[-2:]
    if pending_header and not res:
        res.append(Entry(header=pending_header))
    return res


def _split_header(header: list[str]) -> tuple[str, str]:
    """Best effort (title, company). Unknown parts stay in title; the user fixes them in the KB editor."""
    joined = " | ".join(DATE_RANGE.sub("", h).strip(" |,–—-") for h in header if DATE_RANGE.sub("", h).strip(" |,–—-"))
    parts = [p.strip() for p in re.split(r"\s*(?:\||·|@|\bat\b|，|,|\s[–—-]\s)\s*", joined) if p.strip()]
    if len(parts) >= 2:
        return parts[0][:120], parts[1][:120]
    return (joined[:120] or "(untitled)"), ""


def skills_in(text: str) -> list[str]:
    return sorted(k for k, rx in _SKILL_RX.items() if rx.search(text))


def _norm(s: str) -> str:
    return re.sub(r"\W+", "", s.lower())


# ---------------------------------------------------------------- import

def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def find_resumes(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED
                  and not p.name.startswith("~$"))


def stage(src: Path, stage_dir: Path | None = None) -> Path:
    stage_dir = stage_dir or STAGE_DIR
    stage_dir.mkdir(parents=True, exist_ok=True)
    dest = stage_dir / src.name
    if not dest.exists() or sha256_file(dest) != sha256_file(src):
        shutil.copy2(src, dest)
    return dest


def import_resume(conn, path: str | Path, denylist: list[str] | None = None, suggest_skills: bool = True) -> ResumeReport:
    path = Path(path)
    sha = sha256_file(path)
    rep = ResumeReport(path.name, sha)
    if denylist is None:
        # Pending denylist candidates count as confidential until the user rejects them (conservative).
        from copilot.kb import denylist_candidates as DC
        denylist = S.load_denylist() + [c["term"] for c in DC.pending()]
    text = extract_text(path)
    ocr_used = False
    if len(text.strip()) < 50 and path.suffix.lower() == ".pdf":
        from copilot.kb import ocr as OCR
        if OCR.available_languages():
            res = OCR.ocr_pdf(path, "zh-Hant-TW" if "zh-Hant-TW" in OCR.available_languages() else OCR.available_languages()[0])
            text, ocr_used = res.text, True
            rep.ocr = res.stats()
            rep.warnings.append(f"scanned PDF: text from local Windows OCR ({res.stats()['low_confidence_lines']} low-confidence lines)")
    rep.chars = len(text)
    if len(text.strip()) < 50:
        rep.warnings.append("almost no text extracted (scanned/image PDF?) — nothing imported")
        return rep
    secs = split_sections(text)
    evidence = f"resume file: {path.name}" + (" (OCR)" if ocr_used else "")
    existing = {_norm(r["title"] + json.dumps(json.loads(r["body"]).get("bullets", []), ensure_ascii=False))
                for r in conn.execute("SELECT title, body FROM kb_item WHERE evidence_source LIKE 'resume file:%'")}
    existing_ach = {_norm(r["title"]) for r in conn.execute("SELECT title FROM kb_item WHERE kind='achievement'")}

    def conf_for(s: str) -> str:
        if not scan_confidential(s, denylist).clean:
            rep.confidential += 1
            return "confidential"
        return "private"

    def add(kind, title, body, parent=None, n=0):
        key = f"resume:{sha[:12]}:{kind}:{n}:{_norm(title)[:40]}"
        if conn.execute("SELECT 1 FROM kb_item WHERE external_key=?", (key,)).fetchone():
            rep.duplicates += 1
            return None
        sig = _norm(title + json.dumps(body.get("bullets", []), ensure_ascii=False))
        if kind != "achievement" and sig in existing:
            rep.duplicates += 1
            return None
        existing.add(sig)
        blob = title + "\n" + json.dumps(body, ensure_ascii=False)
        body = dict(body, needs_review=True)
        rep.created += 1
        return store.save_item(conn, kind=kind, title=title, body=body, parent_id=parent, evidence_source=evidence,
                               verification="unverified", confidentiality=conf_for(blob), external_key=key)

    conn.execute("BEGIN")
    try:
        for name, lines in secs.items():
            if name == "_preamble":
                rep.sections[name] = {"lines": len(lines), "entries": 0, "action": "not imported (contact block)"}
                continue
            ents = entries(lines) if name in ("experience", "projects", "education", "awards") else []
            rep.sections[name] = {"lines": len(lines), "entries": len(ents)}
            if name in ("experience", "projects"):
                kind = "experience" if name == "experience" else "project"
                for i, e in enumerate(ents):
                    title, company = _split_header(e.header)
                    body = {"title": title, "company": company, "start": e.start, "end": e.end,
                            "header_lines": e.header, "source_section": name}
                    if kind == "project":
                        body["bullets"] = e.bullets
                    if kind == "experience" and e.start:
                        twin = conn.execute("""SELECT id FROM kb_item WHERE kind='experience' AND evidence_source LIKE 'resume file:%'
                                               AND json_extract(body,'$.start')=? AND COALESCE(json_extract(body,'$.end'),'')=?""",
                                            (e.start, e.end)).fetchone()
                        if twin:        # same dates in another resume (often the EN/ZH version of one job)
                            body["possible_duplicate_of"] = twin["id"]
                    pid = add(kind, title if not company else f"{title} — {company}", body, n=i)
                    if pid and kind == "experience":
                        for j, b in enumerate(e.bullets):
                            if _norm(b[:80]) in existing_ach:
                                rep.duplicates += 1
                                continue
                            existing_ach.add(_norm(b[:80]))
                            add("achievement", b[:80], {"text": b}, parent=pid, n=i * 1000 + j)
            elif name == "education":
                for i, e in enumerate(ents):
                    title, school = _split_header(e.header)
                    add("education", title, {"school": school, "start": e.start, "end": e.end,
                                             "header_lines": e.header, "notes": "\n".join(e.bullets)}, n=i)
            elif name == "awards":
                for i, e in enumerate(ents):
                    add("achievement", " ".join(e.header)[:120], {"text": " ".join(e.header + e.bullets),
                                                                  "date": e.start}, n=i)
            elif name == "certifications":
                for i, l in enumerate(lines):
                    add("certification", BULLET.sub("", l)[:160], {"line": l}, n=i)
            elif name == "languages":
                for i, l in enumerate(lines):
                    add("language", BULLET.sub("", l)[:120], {"line": l}, n=i)
            elif name == "summary":
                add("note", f"Summary from {path.name}", {"summary": "\n".join(lines), "kind_hint": "profile summary"})
            elif name == "skills":
                add("note", f"Skills section from {path.name}", {"lines": lines})
        if suggest_skills:
            have = {r["skill"] for r in conn.execute("SELECT skill FROM user_skill")}
            for sk in skills_in(text):
                if sk not in have:
                    store.save_skill(conn, sk, "working", verification="unverified")
                    rep.skills_suggested.append(sk)
        conn.execute("INSERT INTO import_run(kind, file_name, file_sha256, report) VALUES ('resume',?,?,?)",
                     (path.name, sha, json.dumps(rep.to_dict(), ensure_ascii=False)))
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    if not any(k in rep.sections for k in ("experience", "projects")):
        rep.warnings.append("no Experience/Projects heading recognised — check the KB 'note' records and split manually")
    return rep
