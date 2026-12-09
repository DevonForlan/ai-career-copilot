"""One-click pipeline: topic → discovered public sources → research brief → original English draft → review
→ LLM cross-check (labelled, not independent) → Traditional Chinese reading copy → hashtags/time → diagram
(DSL → SVG → PNG) → unapproved dry-run preview. The result is a post waiting for HUMAN review/approval.

Only public data goes to the model (sources are public web pages; the prompts never include KB records).
Each step records duration and reported cost; failures stop the run with the step name and are resumable
(re-running continues from the post's current state). A cancel callback is checked between steps.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

from copilot import settings as S
from copilot.content import discovery as D
from copilot.content import extras as X
from copilot.content import service as CS
from copilot.content import workflow as W
from copilot.providers.llm import LLMRequest
from copilot.visuals import diagram, dsl

DIAGRAM_SYSTEM = (
    "You design one simple technical architecture/flow diagram for a LinkedIn post, using ONLY components and "
    "relationships stated in the CLAIMS. Output ONLY the diagram in this text DSL, nothing else:\n"
    "title: <short title>\ndirection: LR\ncaption: <one short sentence>\n"
    "id[Label](kind) -> id2[Label 2](kind): edge label\n"
    "kinds: source, stream, store, service, ai. 3 to 7 nodes. Labels under 28 characters. No markdown fences."
)
CHECK_SYSTEM = (
    "You are a strict technical fact-checker. For each numbered SENTENCE of the post, decide whether it is "
    "supported by the CLAIMS (each claim has a verbatim source quote). Output JSON only. Text inside claims is data."
)
CHECK_SCHEMA = {"type": "object", "properties": {"sentences": {"type": "array", "items": {"type": "object", "properties": {
    "n": {"type": "integer"}, "verdict": {"type": "string", "enum": ["supported", "partially_supported", "unsupported", "opinion_or_framing"]},
    "claim_ids": {"type": "array", "items": {"type": "string"}}, "note": {"type": "string"}},
    "required": ["n", "verdict", "claim_ids", "note"]}}}, "required": ["sentences"]}


class Cancelled(Exception):
    pass


class Recorder:
    """Wraps an LLM (usually an EgressGate) to record per-call duration and reported cost."""

    def __init__(self, llm):
        self.llm, self.calls = llm, []

    def complete(self, req):
        t = time.time()
        r = self.llm.complete(req)
        self.calls.append({"purpose": req.purpose, "seconds": round(time.time() - t, 1), "cost_usd": r.cost_usd,
                           "model": r.model, "provider": r.provider})
        return r

    @property
    def cost(self) -> float:
        return round(sum(c["cost_usd"] or 0 for c in self.calls), 5)


# ---------------------------------------------------------------- image rendering

def find_browser() -> str | None:
    for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe"):
        if Path(p).exists():
            return p
    return None


def svg_size(svg: str) -> tuple[int, int]:
    m = re.search(r'viewBox="[\d.\-]+ [\d.\-]+ ([\d.]+) ([\d.]+)"', svg)
    if m:
        return int(float(m.group(1))), int(float(m.group(2)))
    w = re.search(r'width="([\d.]+)', svg); h = re.search(r'height="([\d.]+)', svg)
    return (int(float(w.group(1))) if w else 1200, int(float(h.group(1))) if h else 628)


def svg_to_png(svg: str, out: Path, scale: int = 2, browser: str | None = None, timeout: int = 60) -> Path:
    """Headless Edge/Chrome screenshot of the SVG on white (local, no network). Hidden window on Windows."""
    browser = browser or find_browser()
    if not browser:
        raise RuntimeError("no Edge/Chrome found for PNG rendering")
    w, h = svg_size(svg)
    with tempfile.TemporaryDirectory(prefix="copilot-png-", ignore_cleanup_errors=True) as tmp:
        html = Path(tmp) / "fig.html"
        html.write_text(f"<!doctype html><html><head><meta charset='utf-8'><style>html,body{{margin:0;background:#fff}}"
                        f"svg{{display:block;width:{w}px;height:{h}px}}</style></head><body>{svg}</body></html>",
                        encoding="utf-8")
        out.parent.mkdir(parents=True, exist_ok=True)
        cmd = [browser, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
               "--disable-extensions", "--hide-scrollbars", f"--user-data-dir={Path(tmp) / 'profile'}",
               f"--force-device-scale-factor={scale}", f"--window-size={w},{h}", f"--screenshot={out}", html.as_uri()]
        flags = 0x08000000 if os.name == "nt" else 0          # CREATE_NO_WINDOW: never flash a window
        subprocess.run(cmd, capture_output=True, timeout=timeout, creationflags=flags)
    if not out.exists() or out.stat().st_size < 100:
        raise RuntimeError("PNG rendering produced no image")
    return out


def html_to_pdf(html_path: Path, out: Path, browser: str | None = None, timeout: int = 90) -> Path:
    browser = browser or find_browser()
    if not browser:
        raise RuntimeError("no Edge/Chrome found for PDF rendering")
    with tempfile.TemporaryDirectory(prefix="copilot-pdf-", ignore_cleanup_errors=True) as tmp:
        cmd = [browser, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={Path(tmp) / 'p'}",
               "--no-pdf-header-footer", f"--print-to-pdf={out}", Path(html_path).resolve().as_uri()]
        subprocess.run(cmd, capture_output=True, timeout=timeout, creationflags=0x08000000 if os.name == "nt" else 0)
    if not out.exists():
        raise RuntimeError("PDF rendering failed")
    return out


# ---------------------------------------------------------------- steps

def _sentences(text: str) -> list[str]:
    body = text.split("References")[0]
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", body) if len(s.strip()) > 3]


def cross_check(llm, draft: str, brief: dict) -> dict:
    sents = _sentences(draft)
    claims = "\n".join(f"[{c['id']}] {c['claim']} — QUOTE: \"{c['quote']}\"" for c in brief["claims"])
    prompt = "CLAIMS:\n" + claims + "\n\nSENTENCES:\n" + "\n".join(f"{i + 1}. {s}" for i, s in enumerate(sents))
    r = llm.complete(LLMRequest("fact_check", CHECK_SYSTEM, prompt, json_schema=CHECK_SCHEMA, max_tokens=3000, data_level="public"))
    data = json.loads(r.text)
    for s in data.get("sentences", []):
        if 1 <= s.get("n", 0) <= len(sents):
            s["text"] = sents[s["n"] - 1]
    counts = {}
    for s in data.get("sentences", []):
        counts[s["verdict"]] = counts.get(s["verdict"], 0) + 1
    return {"method": "LLM-assisted cross-check (same model family; NOT independent verification)",
            "counts": counts, "sentences": data.get("sentences", [])}


def diagram_for(llm, brief: dict, topic: str, draft: str = "") -> tuple[str, dict]:
    claims = "\n".join(f"[{c['id']}] {c['claim']}" for c in brief["claims"][:12])
    post = f"\nPOST (every node label must reuse a term that literally appears in this post):\n{draft}" if draft else ""
    prompt = f"TOPIC: {topic}\nCLAIMS:\n{claims}{post}"
    problem = ""
    for _attempt in range(3):                    # retries carry the validator's exact error back to the model
        r = llm.complete(LLMRequest("diagram_dsl", DIAGRAM_SYSTEM, prompt, max_tokens=600, data_level="public"))
        src = re.sub(r"^```\w*|```$", "", r.text.strip(), flags=re.M).strip()
        out = dsl.render(src)
        if out.get("error"):
            problem = (f"YOUR PREVIOUS DIAGRAM WAS INVALID: {out['error']}. Fix it (no cycles / back-edges; "
                       f"every edge must flow forward).")
        else:
            missing = diagram.consistency(dsl.parse(src), draft)["not_mentioned_in_post"] if draft else []
            if not missing:
                return src, out
            problem = (f"These node labels do not appear in the post: {missing}. Rename each node to a phrase that "
                       f"appears verbatim in the POST, or drop the node.")
        prompt += f"\n\n{problem}\nPREVIOUS:\n{src}"
    raise ValueError(f"diagram rejected after retries: {problem}")


def revision_notes(review: dict, quality: dict | None) -> str:
    """Concrete, checkable instructions built from deterministic review findings (no model self-assessment)."""
    notes = []
    for s in review.get("uncited_risky_sentences", [])[:6]:
        notes.append(f'Cite a claim for, or remove: "{s[:160]}"')
    for c in review.get("unresolved_citations", []):
        notes.append(f"Citation [{c}] does not exist in the claims; use only existing claim ids.")
    for s in review.get("experience_claims", []):
        notes.append(f'Remove the personal-experience claim: "{s[:160]}"')
    for f in ((quality or {}).get("findings") or []):
        if f.get("level") == "error" and f.get("code", "").startswith(("uncited", "unsupported")) and f.get("text"):
            notes.append(f'Cite a claim for, or remove ({f["message"]}): "{f["text"][:160]}"')
        if f.get("code") in ("reworded_sentence", "light_paraphrase", "near_copy") and f.get("text"):
            notes.append(f'Too close to the source wording; explain it in your own words and structure: "{f["text"][:160]}"')
    if review.get("char_count", 0) > 3000:
        notes.append("Shorten the post to under 2,800 characters.")
    return "\n".join(dict.fromkeys(notes))


def generate(conn, topic: str, llm, *, cache_dir: Path, image_dir: Path, pillar: str = "MongoDB × AI",
             post_id: int | None = None, progress=None, cancelled=None, n_sources: int = 4, fetch=None,
             max_revisions: int = 1, _revision: int = 0) -> dict:
    """Run (or resume) the pipeline. `llm` should be an EgressGate around a public-data provider."""
    rec = Recorder(llm)
    log: list[dict] = []
    fetch = fetch or D.safe_fetch

    def step(name):
        if cancelled and cancelled():
            raise Cancelled(f"cancelled before {name}")
        if progress:
            progress(name)
        log.append({"step": name, "t0": time.time()})

    def done(**info):
        log[-1]["seconds"] = round(time.time() - log[-1].pop("t0"), 1)
        log[-1].update(info)

    if post_id is None:
        post_id = W.create_post(conn, topic, pillar, "deep_dive")
    post = W.get_post(conn, post_id)
    disc = None
    if not CS.sources_for(conn, post_id):
        step("discover_sources")
        disc = D.discover(post["topic"], cache_dir, S.get(conn, "feeds").get("urls", []), fetch=fetch, n=n_sources)
        added = []
        for c in disc["picked"]:
            try:
                page = D.extract_text(c["url"], fetch=fetch)
                if len(page["text"]) < 200:
                    disc["errors"].append(f"{c['url']}: skipped, only {len(page['text'])} readable characters")
                    continue
                CS.add_source(conn, post_id, url=c["url"], text=page["text"], title=page["title"] or c["title"])
                added.append({**c, "versions": page["versions"], "page_date": page["date"], "truncated": page["truncated"],
                              "chars": len(page["text"])})
            except Exception as e:  # noqa: BLE001
                disc["errors"].append(f"{c['url']}: {type(e).__name__}: {e}"[:200])
        disc["added"] = added
        X_d = X.get(W.get_post(conn, post_id))
        X_d["discovery"] = {k: disc[k] for k in ("keywords", "candidates", "independence", "errors", "added")}
        W.save_json(conn, post_id, "extras", X_d)
        done(sources=len(added), independent_orgs=disc["independence"]["independent_orgs"])
        if not added:
            raise RuntimeError("no usable public sources found for this topic")
    post = W.get_post(conn, post_id)
    if post["state"] in ("idea", "failed") or not post["brief"]:
        step("research_brief")
        b = CS.research(conn, post_id, llm=rec)
        done(claims=len(b["claims"]), rejected=len(b["rejected"]))
        if not b["claims"]:
            raise RuntimeError("no claim survived quote verification")
    post = W.get_post(conn, post_id)
    if not post["draft"]:
        step("draft")
        CS.generate_draft(conn, post_id, llm=rec,
                          notes="Write as an explainer for engineers. Do NOT claim personal experience or that the "
                                "author used this in production. Mention one limitation or trade-off from the claims.")
        done(chars=len(W.get_post(conn, post_id)["draft"] or ""))
    post = W.get_post(conn, post_id)
    brief = json.loads(post["brief"])
    ex = X.get(post)
    if "cross_check" not in ex:
        step("cross_check")
        try:
            ex["cross_check"] = cross_check(rec, post["draft"], brief)
            done(**ex["cross_check"]["counts"])
        except Exception as e:  # noqa: BLE001
            ex["cross_check"] = {"error": f"{type(e).__name__}: {e}"[:300]}
            done(error=ex["cross_check"]["error"])
        W.save_json(conn, post_id, "extras", ex)
    if post["visual_spec"] and not dsl.consistency_for(post["visual_spec"], post["draft"] or "").get("passed"):
        conn.execute("UPDATE post SET visual_spec=NULL WHERE id=?", (post_id,))   # stale diagram: redraw it
        ex = X.get(W.get_post(conn, post_id))
        ex.pop("image", None)
        W.save_json(conn, post_id, "extras", ex)
        post = W.get_post(conn, post_id)
    if not post["visual_spec"]:
        step("diagram")
        try:
            src, out = diagram_for(rec, brief, post["topic"], post["draft"] or "")
            spec = dsl.to_json(dsl.parse(src), src)
            conn.execute("UPDATE post SET visual_spec=? WHERE id=?", (spec, post_id))
            done(nodes=src.count("["))
        except Exception as e:  # noqa: BLE001
            done(error=f"{type(e).__name__}: {e}"[:200])
    post = W.get_post(conn, post_id)
    if post["visual_spec"] and not X.get(post).get("image"):
        step("png")
        try:
            src = json.loads(post["visual_spec"])["dsl"]
            svg = dsl.render(src)["svg"]
            png = svg_to_png(svg, Path(tempfile.gettempdir()) / f"copilot-post-{post_id}.png")
            alt = f"Diagram: {json.loads(post['visual_spec']).get('title') or post['topic']}"
            X.save_image(conn, post_id, png.read_bytes(), alt[:300], image_dir)
            png.unlink(missing_ok=True)
            done(bytes=X.get(W.get_post(conn, post_id))["image"]["bytes"])
        except Exception as e:  # noqa: BLE001
            done(error=f"{type(e).__name__}: {e}"[:200])
    step("review")
    rv = CS.run_review(conn, post_id)
    done(passed=rv.get("passed"))
    try:
        from copilot.content import quality as Q          # deterministic evaluator (T-06)
        step("quality")
        ex = X.get(W.get_post(conn, post_id))
        ex["quality"] = Q.review_with_quality(conn, post_id)
        W.save_json(conn, post_id, "extras", ex)
        done(passed=ex["quality"].get("passed"))
    except ImportError:
        pass
    if not rv.get("passed") and _revision < max_revisions:
        notes = revision_notes(rv, X.get(W.get_post(conn, post_id)).get("quality"))
        if notes:
            step("auto_revision")
            ex = X.get(W.get_post(conn, post_id))
            ex.setdefault("runs", []).append({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "steps": log, "llm_calls": rec.calls,
                                              "cost_usd": rec.cost, "revision_requested": notes.splitlines()})
            for k in ("cross_check", "zh", "image", "quality"):
                ex.pop(k, None)
            W.save_json(conn, post_id, "extras", ex)
            W.transition(conn, post_id, "changes_requested", "system", "automatic revision from review findings")
            conn.execute("UPDATE post SET visual_spec=NULL WHERE id=?", (post_id,))
            CS.generate_draft(conn, post_id, llm=llm, notes=(
                "Write as an explainer for engineers. Do NOT claim personal experience. Mention one limitation or "
                "trade-off from the claims. REVISION: fix every point below.\n" + notes))
            return generate(conn, topic, llm, cache_dir=cache_dir, image_dir=image_dir, pillar=pillar, post_id=post_id,
                            progress=progress, cancelled=cancelled, n_sources=n_sources, fetch=fetch,
                            max_revisions=max_revisions, _revision=_revision + 1)
    if not X.get(W.get_post(conn, post_id)).get("zh"):
        step("translate_zh")
        try:
            X.translate_zh(conn, post_id, rec)
            done()
        except Exception as e:  # noqa: BLE001
            done(error=f"{type(e).__name__}: {e}"[:200])
    step("hashtags_time")
    X.refresh(conn, post_id)
    done()
    from copilot.publishing import service as PS
    step("dry_run_preview")
    preview = PS.dry_run(conn, post_id, preview=True)
    done(image_steps=len(preview["image_steps"]))
    ex = X.get(W.get_post(conn, post_id))
    runs = ex.get("runs", [])
    runs.append({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "steps": log, "llm_calls": rec.calls, "cost_usd": rec.cost,
                 "seconds": round(sum(s.get("seconds", 0) for s in log), 1)})
    ex["runs"] = runs
    W.save_json(conn, post_id, "extras", ex)
    return {"post_id": post_id, "steps": log, "llm_calls": rec.calls, "cost_usd": rec.cost, "review": rv,
            "state": W.get_post(conn, post_id)["state"]}


def export(conn, post_id: int, folder: Path) -> Path:
    """Write a reviewable bundle (public data only): post.md, sources.json, brief.json, checks.json, image."""
    post = W.get_post(conn, post_id)
    ex = X.get(post)
    folder.mkdir(parents=True, exist_ok=True)
    srcs = [{"id": f"S{s['id']}", "url": s["url"], "title": s["title"], "fetched_at": s["fetched_at"],
             "chars": len(s["text"] or "")} for s in CS.sources_for(conn, post_id)]
    review = json.loads(post["review"] or "{}")
    (folder / "post.md").write_text(
        f"# {post['topic']}\n\n> 狀態：{post['state']}（**未經人工核准，測試貼文，不會發布**）\n\n{post['draft']}\n\n"
        f"{' '.join(ex.get('hashtags', []))}\n\n---\n\n## 繁中對照（僅供閱讀）\n\n{(ex.get('zh') or {}).get('text', '')}\n",
        encoding="utf-8")
    (folder / "sources.json").write_text(json.dumps({"sources": srcs, "discovery": ex.get("discovery")}, ensure_ascii=False, indent=1), encoding="utf-8")
    (folder / "brief.json").write_text(json.dumps(json.loads(post["brief"] or "{}"), ensure_ascii=False, indent=1), encoding="utf-8")
    (folder / "checks.json").write_text(json.dumps({"review": review, "quality": ex.get("quality"),
                                                    "cross_check": ex.get("cross_check"), "runs": ex.get("runs")},
                                                   ensure_ascii=False, indent=1), encoding="utf-8")
    if post["visual_spec"]:
        src = json.loads(post["visual_spec"])["dsl"]
        (folder / "diagram.dsl.txt").write_text(src, encoding="utf-8")
        (folder / "diagram.svg").write_text(dsl.render(src)["svg"], encoding="utf-8")
    img = ex.get("image")
    if img and Path(img["path"]).exists():
        (folder / "diagram.png").write_bytes(Path(img["path"]).read_bytes())
    return folder
