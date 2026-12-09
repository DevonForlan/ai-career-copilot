"""Measure the rule parser (copilot/jobs/parse.py) and the rubric's remote-scope logic against the
AI-assisted JD annotation set (tests/fixtures/jd_annotations.json).

The labels are a TECHNICAL annotation made by Claude from the JD text (method "ai_assisted:claude"); they are
not the user's preference. The user's own good/maybe/bad labels live in job_label (/insights) and stay separate.

Two text sources:
  * fixture (default, offline): the short JD excerpts stored in the fixture — used by the regression test.
  * db: the full description from data/copilot.db (job table only) — the real measurement.

    python -m copilot.matching.evaluate [--source fixture|db] [--split dev|test|all] [--errors 15]
    python -m copilot.matching.evaluate --refresh-excerpts      # rebuild excerpts from the DB
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

from copilot.jobs import parse as P
from copilot.matching import engine
from copilot.settings import DEFAULTS

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests" / "fixtures" / "jd_annotations.json"
DB = ROOT / "data" / "copilot.db"
EXCERPT_MAX = 600

SCOPE_MAP = {"home": "home", "global": "global_or_regional", "country": "country", None: None}


# ---------------------------------------------------------------- loading

def load(path: Path = FIXTURE) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def excerpt_text(job: dict) -> str:
    return "\n".join(job["excerpts"])


def db_texts(ids: list[int], path: Path = DB) -> dict[int, str]:
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        q = "SELECT id, description FROM job WHERE id IN (%s)" % ",".join("?" * len(ids))
        return {i: d or "" for i, d in conn.execute(q, ids)}
    finally:
        conn.close()


# ---------------------------------------------------------------- prediction

def predict(job: dict, text: str, prefs: dict | None = None) -> dict:
    """Run the parser + rubric helpers exactly as the scoring pipeline does and return comparable labels."""
    prefs = prefs or DEFAULTS["preferences"]
    facts = P.parse_job(job["title"], text)
    by = lambda t: [f for f in facts if f.fact_type == t]
    visa = by("visa")[0]
    yrs = by("min_years")
    row = {"title": job["title"], "location": job.get("location", ""), "workplace": job.get("ats_workplace", "unknown"),
           "description": text}
    scope = SCOPE_MAP[engine.remote_scope(row, prefs)]
    return {
        "required_skills": {f.value: f.evidence for f in by("skill_required")},
        "preferred_skills": {f.value: f.evidence for f in by("skill_preferred")},
        "visa": (visa.value, visa.evidence),
        "min_years": (int(yrs[0].value), yrs[0].evidence) if yrs else (None, None),
        "seniority": (by("seniority")[0].value, job["title"]),
        "workplace": (row["workplace"], job.get("location")),
        "remote_scope": (scope, job.get("location")),
        "remote_taiwan_ok": (scope in ("home", "global_or_regional") if scope else None, job.get("location")),
    }


# ---------------------------------------------------------------- metrics

def _prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 1.0
    r = tp / (tp + fn) if tp + fn else 1.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3)}


def _skill_ev(job: dict, skill: str) -> str | None:
    return (job.get("evidence", {}).get("skills") or {}).get(skill)


def evaluate(jobs: list[dict], texts: dict[int, str]) -> dict:
    """Per-field metrics.

    Sets (skills): micro P/R/F1 over (job, skill) pairs. Single-valued fields: a label equal to the field's default
    ('NOT_SPECIFIED', None, 'mid_or_unspecified', 'unknown') is a negative; TP = explicit and equal, FP = predicted
    explicit but wrong, FN = gold explicit but missed/wrong (a wrong explicit value counts as both FP and FN).
    """
    defaults = {"visa": "NOT_SPECIFIED", "min_years": None, "seniority": "mid_or_unspecified",
                "workplace": "unknown", "remote_scope": None, "remote_taiwan_ok": None}
    cnt = {k: Counter() for k in ("required_skills", "preferred_skills", "any_skills", *defaults)}
    acc = Counter()
    errors: list[dict] = []
    for job in jobs:
        gold = job["labels"]
        pred = predict(job, texts[job["id"]])
        base = {"id": job["id"], "company": job["company"], "title": job["title"], "split": job["split"]}
        # skills
        g_any = set(gold["required_skills"]) | set(gold["preferred_skills"])
        p_any = set(pred["required_skills"]) | set(pred["preferred_skills"])
        for field, g, p in (("required_skills", set(gold["required_skills"]), set(pred["required_skills"])),
                            ("preferred_skills", set(gold["preferred_skills"]), set(pred["preferred_skills"])),
                            ("any_skills", g_any, p_any)):
            cnt[field].update(tp=len(g & p), fp=len(p - g), fn=len(g - p))
            if field == "preferred_skills":
                continue
            for s in sorted(p - g):
                ev = pred["required_skills"].get(s) or pred["preferred_skills"].get(s)
                errors.append({**base, "field": field, "kind": "FP", "value": s, "evidence": ev,
                               "gold": "preferred" if s in gold["preferred_skills"] else "absent"})
            for s in sorted(g - p):
                errors.append({**base, "field": field, "kind": "FN", "value": s, "evidence": _skill_ev(job, s),
                               "gold": "required" if s in gold["required_skills"] else "preferred"})
        # single-valued fields
        gold_ev = job.get("evidence", {})
        gscope = gold.get("remote_scope")
        gold_single = {"visa": gold["visa"], "min_years": gold["min_years"], "seniority": gold["seniority"],
                       "workplace": gold["workplace"], "remote_scope": gscope,
                       "remote_taiwan_ok": gold.get("remote_region_includes_taiwan") if gscope else None}
        for field, dflt in defaults.items():
            g, (p, pev) = gold_single[field], pred[field]
            if field == "remote_scope" and gscope == "unknown":
                g = None                      # "remote, scope not stated" carries no information to match
            acc[field] += int(g == p)
            if g == p:
                if g != dflt:
                    cnt[field]["tp"] += 1
                continue
            if p != dflt:
                cnt[field]["fp"] += 1
                errors.append({**base, "field": field, "kind": "FP", "value": p, "gold": g, "evidence": pev})
            if g != dflt:
                cnt[field]["fn"] += 1
                ek = "remote_scope" if field == "remote_taiwan_ok" else field
                errors.append({**base, "field": field, "kind": "FN", "value": g, "predicted": p,
                               "evidence": gold_ev.get(ek)})
    n = len(jobs)
    metrics = {k: {**_prf(c["tp"], c["fp"], c["fn"]), **({"accuracy": round(acc[k] / n, 3)} if k in acc else {})}
               for k, c in cnt.items()}
    return {"n_jobs": n, "metrics": metrics, "errors": errors}


def run(source: str = "fixture", split: str = "all", path: Path = FIXTURE) -> dict:
    data = load(path)
    jobs = [j for j in data["jobs"] if split == "all" or j["split"] == split]
    texts = db_texts([j["id"] for j in jobs]) if source == "db" else {j["id"]: excerpt_text(j) for j in jobs}
    missing = [j["id"] for j in jobs if j["id"] not in texts]
    jobs = [j for j in jobs if j["id"] in texts]
    out = evaluate(jobs, texts)
    out["missing_in_source"] = missing
    return out


def top_errors(errors: list[dict], n: int = 15) -> dict[str, list[dict]]:
    """Most frequent FP / FN values per field, with one evidence example each."""
    out: dict[str, list[dict]] = {}
    for kind in ("FP", "FN"):
        groups: dict[tuple, list[dict]] = {}
        for e in errors:
            if e["kind"] == kind:
                groups.setdefault((e["field"], str(e["value"])), []).append(e)
        ranked = sorted(groups.items(), key=lambda kv: -len(kv[1]))[:n]
        out[kind] = [{"field": f, "value": v, "count": len(es), "jobs": [e["id"] for e in es],
                      "example": {"job": f"{es[0]['company']} — {es[0]['title']}", "gold": es[0].get("gold"),
                                  "predicted": es[0].get("predicted"),
                                  "evidence": (es[0].get("evidence") or "")[:200]}} for (f, v), es in ranked]
    return out


# ---------------------------------------------------------------- excerpts (fixture maintenance)

_HEADING_HDR = re.compile("|".join(rx.pattern for rx in (P._PREFERRED_HDR, P._REQUIRED_HDR, P._IGNORE_HDR, P._ROLE_HDR)),
                          re.I)


def _norm(s: str) -> str:
    return " ".join(s.split())


def build_excerpts(description: str, quotes: list[str]) -> list[str]:
    """Short, ordered JD excerpts (each <= EXCERPT_MAX chars) that let the parser be re-run offline:
    lines containing gold evidence, lines where the parser finds something (skills/visa/years), and the
    section headings (required / preferred / ignored boilerplate / role) that steer section classification."""
    lines = description.splitlines()
    keep: dict[int, tuple[int, int] | None] = {}       # line index -> optional (start, end) window anchor
    norm_lines = [_norm(l) for l in lines]
    for q in quotes:
        nq = _norm(q)
        for i, nl in enumerate(norm_lines):
            if nq and nq in nl:
                keep.setdefault(i, None)
                break
    rxs = [*P._SKILL_RX.values(), P.VISA_NEG, P.VISA_POS, P._YEARS, P._YEARS_JA]
    for i, l in enumerate(lines):
        st = l.strip()
        if 0 < len(st) <= 60 and not st.endswith(".") and _HEADING_HDR.search(st):
            keep.setdefault(i, None)
        elif any(rx.search(l) for rx in rxs):
            keep.setdefault(i, None)
    out = []
    for i in sorted(keep):
        l = lines[i].strip()
        if not l:
            continue
        if len(l) > EXCERPT_MAX:          # long paragraph: keep the window around the first relevant hit
            hit = next((m.start() for q in quotes if (m := re.search(re.escape(q[:40]), l))), None)
            if hit is None:
                hit = min((m.start() for rx in rxs if (m := rx.search(l))), default=0)
            s = max(0, min(hit - 150, len(l) - EXCERPT_MAX))
            l = l[s:s + EXCERPT_MAX]
        out.append(l)
    return out


def refresh_excerpts(path: Path = FIXTURE, db_path: Path = DB) -> int:
    data = load(path)
    texts = db_texts([j["id"] for j in data["jobs"]], db_path)
    for j in data["jobs"]:
        if j["id"] not in texts:
            continue
        ev = j.get("evidence", {})
        quotes = [v for k, v in ev.items() if isinstance(v, str)] + list((ev.get("skills") or {}).values())
        j["excerpts"] = build_excerpts(texts[j["id"]], quotes)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return len(texts)


# ---------------------------------------------------------------- CLI

def _table(res: dict) -> str:
    rows = [f"{'field':18} {'P':>6} {'R':>6} {'F1':>6} {'acc':>6}  tp/fp/fn"]
    for k, m in res["metrics"].items():
        rows.append(f"{k:18} {m['precision']:6.3f} {m['recall']:6.3f} {m['f1']:6.3f} "
                    f"{m.get('accuracy', float('nan')):6.3f}  {m['tp']}/{m['fp']}/{m['fn']}")
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--source", choices=["fixture", "db"], default="fixture")
    ap.add_argument("--split", choices=["dev", "test", "all"], default="dev")
    ap.add_argument("--errors", type=int, default=10, help="top-N error groups to print (0 = none)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--refresh-excerpts", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")       # Windows cp950 console: JD quotes contain CJK/emoji
    except (AttributeError, ValueError):
        pass
    if a.refresh_excerpts:
        print("excerpts refreshed for", refresh_excerpts(), "jobs")
        return 0
    res = run(a.source, a.split)
    if a.json:
        print(json.dumps({"n_jobs": res["n_jobs"], "metrics": res["metrics"],
                          "top_errors": top_errors(res["errors"], a.errors)}, ensure_ascii=False, indent=1))
        return 0
    print(f"source={a.source} split={a.split} jobs={res['n_jobs']} parser={P.Fact('x', '', None).extractor} "
          f"rubric={engine.RUBRIC_VERSION}")
    print(_table(res))
    if a.errors:
        for kind, groups in top_errors(res["errors"], a.errors).items():
            print(f"\nTop {kind}:")
            for g in groups:
                print(f"  [{g['count']}] {g['field']}={g['value']}  e.g. {g['example']['job']}: "
                      f"{g['example']['evidence']!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
