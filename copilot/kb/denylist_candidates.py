"""Candidate confidentiality terms gathered from local material the user pointed at (O-06).

Sources (local only, file NAMES only — file contents are never opened):
  * folder names directly under directories the user names (e.g. a work "projects" folder whose sub-folders
    are customer / project names),
  * bracketed tags in those file names, e.g. "【報告書】".
Candidates live in private/denylist_candidates.json (git-ignored) with status pending/accepted/rejected.
Nothing is added to the real denylist until the user accepts it.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from copilot import settings as S

GENERIC = {"新增資料夾", "new folder", "tmp", "temp", "backup", "old", "archive", "misc", "其他", "文件", "資料",
           "報告書", "會議記錄", "附件", "權控表", "log", "logs", "images", "img", "pics", "docs", "document"}


def path() -> Path:
    return S.PRIVATE / "denylist_candidates.json"


def load(p: Path | None = None) -> dict:
    p = p or path()
    if not p.exists():
        return {"candidates": {}}
    return json.loads(p.read_text(encoding="utf-8"))


def save(data: dict, p: Path | None = None) -> None:
    p = p or path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _clean(name: str) -> list[str]:
    out = []
    for tag in re.findall(r"[【\[]([^】\]]{2,30})[】\]]", name):
        out.append(tag.strip())
    base = re.sub(r"[【\[][^】\]]*[】\]]", " ", name)
    base = re.sub(r"[_\-]?v?\d+(\.\d+)*$", "", base).strip(" _-.")
    if base:
        out.append(base)
    return [t for t in out if 2 <= len(t) <= 40 and t.lower() not in GENERIC and not t.isdigit()]


def gather(dirs: list[Path], depth: int = 1) -> dict[str, str]:
    """term -> origin. Only directory names up to `depth` levels below each dir."""
    found: dict[str, str] = {}
    for d in dirs:
        d = Path(d)
        if not d.is_dir():
            continue
        level = [d]
        for lvl in range(depth):
            nxt = []
            for parent in level:
                for child in sorted(parent.iterdir()):
                    if child.is_dir() and not child.name.startswith("."):
                        for t in _clean(child.name):
                            found.setdefault(t, f"folder name (level {lvl + 1}) under {d.name}")
                        nxt.append(child)
            level = nxt
    return found


def add_candidates(terms: dict[str, str], p: Path | None = None, denylist_path: Path | None = None) -> int:
    data = load(p)
    already = {t.lower() for t in S.load_denylist(denylist_path)}
    n = 0
    for t, origin in terms.items():
        if t.lower() in already or t in data["candidates"]:
            continue
        data["candidates"][t] = {"origin": origin, "status": "pending"}
        n += 1
    save(data, p)
    return n


def decide(accept: list[str], reject: list[str], p: Path | None = None, denylist_path: Path | None = None) -> int:
    data = load(p)
    for t in reject:
        if t in data["candidates"]:
            data["candidates"][t]["status"] = "rejected"
    accepted = [t for t in accept if t in data["candidates"]]
    for t in accepted:
        data["candidates"][t]["status"] = "accepted"
    if accepted:
        current = S.load_denylist(denylist_path)
        S.save_denylist(current + [t for t in accepted if t not in current], denylist_path)
    save(data, p)
    return len(accepted)


def pending(p: Path | None = None) -> list[dict]:
    return [{"term": t, **v} for t, v in load(p)["candidates"].items() if v["status"] == "pending"]
