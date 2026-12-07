"""Automatic topic discovery from two kinds of public signal (no LLM, no LinkedIn access):

1. demand — skills most requested by the user's best-matching jobs, crossed with the MongoDB × AI pillars;
2. feeds  — recent items from public RSS/Atom feeds the user configured (Settings → feeds).

Feed content is UNTRUSTED data: only title/link/date are stored; nothing in it is ever executed or obeyed.
A topic idea becomes a post (with the feed URL pre-added as a source) only when the user clicks it.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

from copilot import settings as S
from copilot.content import service as CS
from copilot.content import workflow as W

UA = "personal-content-research/0.1"
PAIRS = {  # skill → angle templates tied to the MongoDB × AI positioning
    "Vector Search": "MongoDB Atlas Vector Search in practice: when to filter before vs after the vector query",
    "RAG": "Grounding a RAG pipeline on MongoDB: chunking, metadata and evaluation",
    "LLM": "Keeping confidential data out of LLM prompts: an egress-gate pattern",
    "Generative AI": "What a database engineer should check before shipping a GenAI feature",
    "Kafka": "MongoDB change streams vs Kafka Connect for CDC: trade-offs",
    "CDC": "Change data capture from MongoDB: resume tokens and exactly-once myths",
    "Kubernetes": "Running MongoDB on Kubernetes: what the operator does and does not solve",
    "Sharding": "Choosing a MongoDB shard key: three mistakes from real workloads",
    "Replica Sets / HA": "Write concern, read preference and what 'durable' really means in a replica set",
    "Observability": "The ten MongoDB metrics worth an alert",
    "Python": "Automating MongoDB operations checks with Python",
    "PostgreSQL": "MongoDB vs PostgreSQL JSONB for a document workload: an honest comparison",
    "Troubleshooting": "A troubleshooting checklist for slow MongoDB queries",
    "Data Pipelines / ETL": "Designing idempotent data pipelines into MongoDB",
}


def demand_ideas(conn, limit: int = 8) -> list[dict]:
    rows = conn.execute("""SELECT f.value AS skill, COUNT(DISTINCT f.job_id) AS jobs FROM job_fact f
                           JOIN job_match m ON m.job_id=f.job_id JOIN job j ON j.id=f.job_id
                           WHERE f.fact_type IN ('skill_required','skill_preferred') AND m.hard_fail IS NULL
                             AND m.score >= 50 AND j.closed_at IS NULL
                           GROUP BY f.value ORDER BY jobs DESC LIMIT 25""").fetchall()
    out = []
    for r in rows:
        if r["skill"] in PAIRS:
            out.append({"title": PAIRS[r["skill"]], "origin": "demand", "score": float(r["jobs"]),
                        "rationale": f"{r['jobs']} 個符合度 ≥50 的職缺要求 {r['skill']}", "source_url": None})
    return out[:limit]


def parse_feed(xml_bytes: bytes, limit: int = 10) -> list[dict]:
    root = ET.fromstring(xml_bytes)
    items = []
    for it in root.iter():
        tag = it.tag.split("}")[-1]
        if tag not in ("item", "entry"):
            continue
        get = lambda name: next((c for c in it if c.tag.split("}")[-1] == name), None)
        t, l = get("title"), get("link")
        # NB: an Element with no children is falsy, so `a or b` would skip a real date element.
        d = next((x for x in (get("pubDate"), get("updated"), get("published")) if x is not None), None)
        link = (l.get("href") if l is not None and l.get("href") else (l.text if l is not None else "")) or ""
        title = re.sub(r"\s+", " ", (t.text or "") if t is not None else "").strip()
        if not title or not link.startswith("http"):
            continue
        date = ""
        if d is not None and d.text:
            try:
                date = parsedate_to_datetime(d.text).date().isoformat()
            except (TypeError, ValueError):
                date = d.text[:10]
        items.append({"title": title[:200], "url": link.strip(), "date": date})
        if len(items) >= limit:
            break
    return items


def feed_ideas(conn, fetch=None, limit_per_feed: int = 5) -> tuple[list[dict], list[str]]:
    import urllib.request
    def _get(url):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read(2_000_000)
    fetch = fetch or _get
    ideas, errors = [], []
    for url in S.get(conn, "feeds").get("urls", []):
        try:
            for it in parse_feed(fetch(url), limit_per_feed):
                ideas.append({"title": it["title"], "origin": "feed", "score": 1.0, "source_url": it["url"],
                              "rationale": f"來源 {url.split('/')[2]} {it['date']}"})
        except Exception as e:  # noqa: BLE001
            errors.append(f"{url}: {type(e).__name__}: {e}"[:200])
    return ideas, errors


def refresh(conn, fetch=None, feeds: bool = True) -> dict:
    ideas = demand_ideas(conn)
    errors: list[str] = []
    if feeds:
        f, errors = feed_ideas(conn, fetch)
        ideas += f
    n = 0
    for i in ideas:
        cur = conn.execute("""INSERT OR IGNORE INTO topic_idea(title, rationale, origin, source_url, score)
                              VALUES (?,?,?,?,?)""", (i["title"], i["rationale"], i["origin"], i["source_url"], i["score"]))
        n += cur.rowcount
    return {"new": n, "seen": len(ideas), "errors": errors}


def list_ideas(conn, status: str = "new", limit: int = 40) -> list[dict]:
    return [dict(r) for r in conn.execute(
        "SELECT * FROM topic_idea WHERE status=? ORDER BY origin='demand' DESC, score DESC, id DESC LIMIT ?", (status, limit))]


def use(conn, idea_id: int, fetcher=None) -> int:
    idea = conn.execute("SELECT * FROM topic_idea WHERE id=?", (idea_id,)).fetchone()
    if not idea:
        raise ValueError("idea not found")
    pillar = "MongoDB × AI" if idea["origin"] == "demand" else ""
    post_id = W.create_post(conn, idea["title"], pillar, "deep_dive")
    if idea["source_url"]:
        try:
            CS.add_source(conn, post_id, url=idea["source_url"], **({"fetcher": fetcher} if fetcher else {}))
        except Exception:  # noqa: BLE001 — the user can add sources by hand
            pass
    conn.execute("UPDATE topic_idea SET status='used', post_id=? WHERE id=?", (post_id, idea_id))
    return post_id


def dismiss(conn, idea_id: int) -> None:
    conn.execute("UPDATE topic_idea SET status='dismissed' WHERE id=?", (idea_id,))
