"""Post extras (AC-3.5): hashtags, suggested posting time, Chinese reading copy, attached image.

Stored in post.extras (JSON). The image is bound to the human approval: approval records the image sha256,
and live publishing refuses an image that changed after approval.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
from pathlib import Path

from copilot.content import workflow as W
from copilot.jobs.parse import _SKILL_RX
from copilot.providers.llm import LLMRequest

TAG = {"MongoDB": "MongoDB", "MongoDB Atlas": "MongoDBAtlas", "Replica Sets / HA": "HighAvailability", "Sharding": "Sharding",
       "PostgreSQL": "PostgreSQL", "Kafka": "Kafka", "CDC": "ChangeDataCapture", "Spark": "ApacheSpark",
       "Data Pipelines / ETL": "DataEngineering", "Python": "Python", "Kubernetes": "Kubernetes", "AWS": "AWS",
       "Observability": "Observability", "LLM": "LLM", "RAG": "RAG", "Vector Search": "VectorSearch",
       "Generative AI": "GenerativeAI", "Troubleshooting": "Troubleshooting", "Redis": "Redis", "Elasticsearch": "Elasticsearch",
       "SQL": "SQL", "Docker": "Docker", "Terraform": "Terraform", "Airflow": "ApacheAirflow"}
PILLAR_TAGS = {"mongodb": ["MongoDB", "Database"], "ai": ["AI", "GenerativeAI"], "data": ["DataEngineering"],
               "career": ["CareerGrowth"]}
NOT_EDITABLE = ("approved", "scheduled", "publishing", "published")
IMAGE_DIR_NAME = "images"


def get(post) -> dict:
    return json.loads(post["extras"] or "{}")


def _save(conn, post_id: int, d: dict) -> None:
    W.save_json(conn, post_id, "extras", d)


def hashtags(topic: str, draft: str, pillar: str = "", limit: int = 5) -> list[str]:
    text = f"{topic}\n{draft}"
    counts = {k: len(rx.findall(text)) for k, rx in _SKILL_RX.items()}
    tags = [TAG[k] for k, n in sorted(counts.items(), key=lambda x: -x[1]) if n and k in TAG]
    for key, extra in PILLAR_TAGS.items():
        if key in (pillar or "").lower() or key in topic.lower():
            tags += extra
    out = []
    for t in tags:
        if t not in out:
            out.append(t)
    return ["#" + t for t in out[:limit]]


def suggested_times(conn) -> dict:
    """Own history first (post_metric), otherwise a stated heuristic — never presented as LinkedIn data."""
    rows = conn.execute("""SELECT strftime('%w', p.updated_at) AS dow, strftime('%H', p.updated_at) AS hr,
                                  AVG(m.impressions) AS imp, COUNT(*) AS n
                           FROM post p JOIN post_metric m ON m.post_id=p.id WHERE p.state='published'
                           GROUP BY 1,2 HAVING n >= 2 ORDER BY imp DESC LIMIT 3""").fetchall() \
        if conn.execute("SELECT name FROM sqlite_master WHERE name='post_metric'").fetchone() else []
    if rows:
        names = "日一二三四五六"
        return {"basis": "你自己已發布貼文的成效（UTC 時間）",
                "slots": [f"星期{names[int(r['dow'])]} {r['hr']}:00 UTC（平均曝光 {int(r['imp'] or 0)}，{r['n']} 篇）" for r in rows]}
    return {"basis": "經驗法則（非 LinkedIn 官方數據）：目標讀者上班日早晨；累積 10 篇以上成效後改用你自己的數據",
            "slots": ["週二–週四 08:00–09:30 台北/新加坡時間（亞太讀者）",
                      "週二–週四 15:00–16:30 台北時間（= 歐洲早上 08:00–09:30 CET）",
                      "避免週五晚上與週末"]}


def refresh(conn, post_id: int) -> dict:
    post = W.get_post(conn, post_id)
    d = get(post)
    d["hashtags"] = hashtags(post["topic"], post["draft"] or "", post["pillar"] or "")
    d["suggested_time"] = suggested_times(conn)
    _save(conn, post_id, d)
    return d


def set_hashtags(conn, post_id: int, tags: str) -> list[str]:
    post = W.get_post(conn, post_id)
    d = get(post)
    d["hashtags"] = ["#" + t.lstrip("#") for t in re.split(r"[\s,]+", tags) if t.strip("#")]
    _save(conn, post_id, d)
    return d["hashtags"]


def translate_zh(conn, post_id: int, llm) -> str:
    """Traditional Chinese reading copy for the user (not published). Public data only (the draft is public)."""
    post = W.get_post(conn, post_id)
    if not post["draft"]:
        raise ValueError("no draft yet")
    r = llm.complete(LLMRequest("post_translate_zh", "Translate the LinkedIn post into Traditional Chinese (Taiwan). "
                                "Keep ONLY product names, API/operator names, code identifiers and acronyms (e.g. MongoDB, $rankFusion, RAG, LLM) "
                                "in English; every ordinary English word must be translated (never leave words like 'always' or "
                                "'enough' untranslated). Keep [C#] citation markers and hashtags unchanged. Translate faithfully; add nothing.",
                                post["draft"], max_tokens=2000, data_level="public"))
    d = get(post)
    d["zh"] = {"text": r.text, "provider": r.provider, "mock": r.provider == "mock",
               "draft_sha": hashlib.sha256(post["draft"].encode()).hexdigest()}
    _save(conn, post_id, d)
    return r.text


# ---------------- image ----------------

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def save_image(conn, post_id: int, data: bytes, alt: str, folder: Path) -> dict:
    post = W.get_post(conn, post_id)
    if post["state"] in NOT_EDITABLE:
        raise W.TransitionError("image can only change before approval (request changes first)")
    if not data.startswith(PNG_MAGIC):
        raise ValueError("not a PNG image")
    if len(data) > 8 * 1024 * 1024:
        raise ValueError("image larger than 8 MB")
    folder.mkdir(parents=True, exist_ok=True)
    sha = hashlib.sha256(data).hexdigest()
    path = folder / f"post-{post_id}-{sha[:10]}.png"
    path.write_bytes(data)
    d = get(post)
    d["image"] = {"path": str(path), "sha256": sha, "bytes": len(data), "alt": alt.strip()[:300]}
    d.pop("image_approved_sha", None)
    _save(conn, post_id, d)
    return d["image"]


def save_image_data_url(conn, post_id: int, data_url: str, alt: str, folder: Path) -> dict:
    m = re.match(r"data:image/png;base64,(.+)$", data_url.strip(), re.S)
    if not m:
        raise ValueError("expected a PNG data URL")
    return save_image(conn, post_id, base64.b64decode(m.group(1)), alt, folder)


def remove_image(conn, post_id: int) -> None:
    post = W.get_post(conn, post_id)
    if post["state"] in NOT_EDITABLE:
        raise W.TransitionError("image can only change before approval")
    d = get(post)
    d.pop("image", None); d.pop("image_approved_sha", None)
    _save(conn, post_id, d)


def on_approved(conn, post_id: int) -> None:
    """Called right after human approval: binds the current image (if any) to the approval."""
    post = W.get_post(conn, post_id)
    d = get(post)
    if d.get("image"):
        d["image_approved_sha"] = d["image"]["sha256"]
        _save(conn, post_id, d)


def approved_image(post) -> tuple[bytes, dict] | None:
    d = get(post)
    img = d.get("image")
    if not img:
        return None
    data = Path(img["path"]).read_bytes()
    if hashlib.sha256(data).hexdigest() != d.get("image_approved_sha"):
        raise W.TransitionError("image changed after approval — request changes and approve again")
    return data, img
