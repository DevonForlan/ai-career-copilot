"""Import LinkedIn's official "Download your data" archive into the knowledge base — locally only.

Privacy rules (SECURITY_DESIGN §7, Issue #2):
- The archive is copied to private/linkedin_export/ (git-ignored) and never sent anywhere.
- Imported: Profile (headline/summary/industry/location only), Positions, Education, Skills,
  Certifications, Languages, Projects, Honors, Courses, and the user's own Shares (as writing samples).
- NOT imported into the KB: Connections, Messages, Invitations, Email Addresses, Phone Numbers,
  birth date, address, ad/targeting data. For these we record only the column names and row counts
  in the field-check report (to document the real exported schema), never values.
- Everything imported starts as confidentiality=private, verification=self_reported, allowed_*=0;
  the user promotes items explicitly in the KB UI.
- Re-importing is idempotent (kb_item.external_key).
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import shutil
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from copilot.jobs.parse import _SKILL_RX
from copilot.kb import store

ROOT = Path(__file__).resolve().parents[2]
STAGE_DIR = ROOT / "private" / "linkedin_export"

# canonical field -> accepted header variants (case-insensitive). LinkedIn has renamed columns over time.
ALIASES = {
    "first_name": ["first name"], "last_name": ["last name"], "headline": ["headline"], "summary": ["summary"],
    "industry": ["industry"], "geo": ["geo location", "location"],
    "company": ["company name", "company"], "title": ["title", "position"], "description": ["description"],
    "location": ["location"], "start": ["started on", "start date"], "end": ["finished on", "end date"],
    "school": ["school name"], "degree": ["degree name", "degree"], "notes": ["notes"], "activities": ["activities"],
    "name": ["name"], "authority": ["authority"], "url": ["url"], "license": ["license number"],
    "proficiency": ["proficiency"], "date": ["date", "issued on"], "commentary": ["sharecommentary", "share commentary", "commentary"],
    "share_link": ["sharelink", "share link"],
}
SENSITIVE_PROFILE_COLUMNS = {"birth date", "address", "zip code", "maiden name", "instant messengers", "twitter handles"}
NOT_IMPORTED = {"connections", "messages", "invitations", "email addresses", "phonenumbers", "phone numbers",
                "ad_targeting", "inferences_about_you", "guide_messages", "learning_coach_messages", "receipts",
                "registration", "contacts", "imported contacts", "whatsapp phone numbers", "security challenges"}


@dataclass
class ImportReport:
    archive: str
    sha256: str
    files: dict = field(default_factory=dict)        # file -> {"columns": [...], "rows": n, "action": ...}
    created: int = 0
    updated: int = 0
    skipped: int = 0
    skills_linked: int = 0
    warnings: list = field(default_factory=list)
    connections_schema: dict | None = None           # columns + whether email/company/position columns are populated (counts only)

    def to_dict(self):
        return self.__dict__


MAX_MEMBER_BYTES = 100 * 1024 * 1024       # one CSV (LinkedIn exports are far smaller)
MAX_TOTAL_BYTES = 400 * 1024 * 1024


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def stage_archive(src: str | Path, stage_dir: Path | None = None) -> Path:
    """Copy the downloaded zip into private/linkedin_export/ (git-ignored)."""
    src = Path(src)
    stage_dir = stage_dir or STAGE_DIR
    stage_dir.mkdir(parents=True, exist_ok=True)
    dest = stage_dir / src.name
    if dest.resolve() != src.resolve():
        shutil.copy2(src, dest)
    return dest


def find_archives(folder: Path) -> list[Path]:
    pats = ("Basic_LinkedInDataExport*.zip", "Complete_LinkedInDataExport*.zip", "LinkedInDataExport*.zip")
    out = []
    for p in pats:
        out += folder.glob(p)
    return sorted(set(out), key=lambda p: p.stat().st_mtime, reverse=True)


def _read_csvs(path: Path) -> dict[str, list[dict]]:
    """Return {basename_lower_without_ext: rows}. Handles LinkedIn's 'Notes:' preamble in Connections.csv."""
    out = {}
    def parse(name, raw: bytes):
        text = raw.decode("utf-8-sig", errors="replace")
        lines = text.splitlines()
        # Skip preamble until a line that looks like a header (contains a comma and no leading 'Notes')
        start = 0
        for i, l in enumerate(lines[:10]):
            if l.strip() and not l.lower().startswith("notes") and "," in l and not l.startswith('"When exporting'):
                start = i
                break
        rows = list(csv.DictReader(io.StringIO("\n".join(lines[start:]))))
        out[Path(name).stem.lower()] = rows
    if path.is_dir():
        for f in path.rglob("*.csv"):
            parse(f.name, f.read_bytes())
    else:
        with zipfile.ZipFile(path) as z:            # read in memory only: members are never extracted to disk
            total = 0
            for info in z.infolist():
                if info.filename.lower().endswith(".csv") and not info.is_dir():
                    # zip-bomb guards: per-file and total uncompressed size, and compression ratio
                    if info.file_size > MAX_MEMBER_BYTES or (info.compress_size and info.file_size / info.compress_size > 200):
                        raise ValueError(f"archive member too large or over-compressed: {Path(info.filename).name}")
                    total += info.file_size
                    if total > MAX_TOTAL_BYTES:
                        raise ValueError("archive CSV content exceeds size limit")
                    parse(info.filename, z.read(info))
    return out


def _get(row: dict, canon: str) -> str:
    lower = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
    for alias in ALIASES.get(canon, [canon]):
        if alias in lower and lower[alias]:
            return lower[alias]
    return ""


def _key(*parts) -> str:
    return "linkedin:" + hashlib.sha1("|".join(p or "" for p in parts).encode()).hexdigest()[:20]


def _split_bullets(desc: str) -> list[str]:
    if not desc:
        return []
    parts = []
    for line in desc.replace("\r", "").split("\n"):
        line = line.strip().lstrip("•-*·▪◦").strip()
        if len(line) >= 15:
            parts.append(line)
    return parts if len(parts) >= 2 else ([desc.strip()] if len(desc.strip()) >= 15 else [])


def import_archive(conn, path: str | Path) -> ImportReport:
    path = Path(path)
    rep = ImportReport(path.name, sha256_file(path) if path.is_file() else "directory")
    data = _read_csvs(path)
    for name, rows in data.items():
        cols = list(rows[0].keys()) if rows else []
        rep.files[name] = {"columns": cols, "rows": len(rows), "action": "recorded schema only"}

    def upsert(kind, title, body, ext, parent=None, conf="private", evidence="LinkedIn data export"):
        existing = conn.execute("SELECT id FROM kb_item WHERE external_key=?", (ext,)).fetchone()
        if existing:
            conn.execute("UPDATE kb_item SET title=?, body=?, updated_at=strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE id=?",
                         (title, json.dumps(body, ensure_ascii=False), existing["id"]))
            rep.updated += 1
            return existing["id"]
        rep.created += 1
        return store.save_item(conn, kind=kind, title=title, body=body, parent_id=parent, evidence_source=evidence,
                               verification="self_reported", confidentiality=conf, external_key=ext)

    conn.execute("BEGIN")
    try:
        if "profile" in data and data["profile"]:
            r = data["profile"][0]
            sens = [c for c in r if c and c.strip().lower() in SENSITIVE_PROFILE_COLUMNS and (r[c] or "").strip()]
            if sens:
                rep.warnings.append(f"Profile.csv contains sensitive columns not imported: {sorted(sens)}")
            name = " ".join(x for x in (_get(r, "first_name"), _get(r, "last_name")) if x)
            upsert("profile", name or "LinkedIn profile",
                   {"name": name, "headline": _get(r, "headline"), "summary": _get(r, "summary"),
                    "industry": _get(r, "industry"), "location": _get(r, "geo")}, "linkedin:profile")
            rep.files["profile"]["action"] = "imported (name/headline/summary/industry/location)"

        for r in data.get("positions", []):
            company, title, start = _get(r, "company"), _get(r, "title"), _get(r, "start")
            if not (company or title):
                rep.skipped += 1
                continue
            desc = _get(r, "description")
            exp_id = upsert("experience", f"{title} — {company}",
                            {"company": company, "title": title, "location": _get(r, "location"), "start": start,
                             "end": _get(r, "end"), "description": desc}, _key("pos", company, title, start))
            for b in _split_bullets(desc):
                upsert("achievement", b[:80], {"text": b}, _key("ach", company, title, start, b), parent=exp_id)
        if "positions" in data:
            rep.files["positions"]["action"] = "imported as experience + achievement bullets"

        for r in data.get("education", []):
            school = _get(r, "school")
            if not school:
                rep.skipped += 1; continue
            upsert("education", f"{_get(r, 'degree')} — {school}".strip(" —"),
                   {"school": school, "degree": _get(r, "degree"), "start": _get(r, "start"), "end": _get(r, "end"),
                    "notes": _get(r, "notes"), "activities": _get(r, "activities")}, _key("edu", school, _get(r, "degree")))
        for r in data.get("certifications", []):
            n = _get(r, "name")
            if not n:
                rep.skipped += 1; continue
            upsert("certification", n, {"authority": _get(r, "authority"), "url": _get(r, "url"),
                                        "start": _get(r, "start"), "end": _get(r, "end")}, _key("cert", n, _get(r, "authority")))
        for r in data.get("languages", []):
            n = _get(r, "name")
            if n:
                upsert("language", n, {"proficiency": _get(r, "proficiency")}, _key("lang", n))
        for fname, kind in (("projects", "project"), ("honors", "achievement"), ("courses", "learning")):
            for r in data.get(fname, []):
                t = _get(r, "title") or _get(r, "name")
                if t:
                    upsert(kind, t, {"description": _get(r, "description"), "url": _get(r, "url"),
                                     "start": _get(r, "start"), "end": _get(r, "end")}, _key(fname, t))
        for r in data.get("skills", []):
            n = _get(r, "name")
            if not n:
                continue
            item_id = upsert("skill", n, {"source": "linkedin"}, _key("skill", n))
            for canon, rx in _SKILL_RX.items():
                if rx.fullmatch(n.strip()) or n.strip().lower() == canon.lower():
                    exists = conn.execute("SELECT 1 FROM user_skill WHERE skill=?", (canon,)).fetchone()
                    if not exists:
                        # Level unknown from LinkedIn: stored as 'working' + 'unverified' until the user rates it.
                        store.save_skill(conn, canon, "working", evidence_item=item_id, verification="unverified")
                        rep.skills_linked += 1
                    break
        # The user's own published posts are public by definition → writing samples for the style profile.
        for r in data.get("shares", []):
            text = _get(r, "commentary")
            if len(text) >= 80:
                upsert("writing_sample", text[:60], {"text": text, "date": _get(r, "date"), "url": _get(r, "share_link")},
                       _key("share", _get(r, "date"), text[:40]), conf="public", evidence="LinkedIn Shares.csv")
        for f in ("education", "certifications", "languages", "projects", "honors", "courses", "skills", "shares"):
            if f in data:
                rep.files[f]["action"] = "imported"
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise

    if "connections" in data:
        rows = data["connections"]
        cols = list(rows[0].keys()) if rows else []
        def filled(canon_names):
            for c in cols:
                if c and c.strip().lower() in canon_names:
                    return sum(1 for r in rows if (r.get(c) or "").strip())
            return None
        rep.connections_schema = {
            "rows": len(rows), "columns": cols,
            "email_filled": filled({"email address"}), "company_filled": filled({"company"}),
            "position_filled": filled({"position"}),
            "note": "Counts only; connection data is third-party PII and is not imported into the KB.",
        }
        rep.files["connections"]["action"] = "NOT imported (third-party PII) — schema/counts only"
    for name in rep.files:
        if name in NOT_IMPORTED and name != "connections":
            rep.files[name]["action"] = "NOT imported (privacy) — schema only"
    conn.execute("INSERT INTO import_run(kind, file_name, file_sha256, report) VALUES ('linkedin_export',?,?,?)",
                 (rep.archive, rep.sha256, json.dumps(rep.to_dict(), ensure_ascii=False)))
    return rep
