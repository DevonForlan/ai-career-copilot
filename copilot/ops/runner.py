"""Daily background run: resumable, retried, de-duplicated, logged, budget-capped. LOCAL ONLY.

It never posts, applies, sends messages/InMail/email or buys anything. Its only outward traffic is reading public
pages (ATS job APIs, RSS, official docs/sitemaps, GitHub/arXiv APIs) and — for the optional daily draft — calling the
public-data content provider (Claude Code CLI) under the monthly budget cap. Drafts it creates stay `in_review`.

State: data/ops/state-YYYY-MM-DD.json records finished steps, so a re-run the same day resumes instead of repeating.
Lock:  data/ops/daily.lock prevents two overlapping runs (stale after 3 h).
Logs:  logs/daily-YYYY-MM-DD.jsonl (one JSON line per event).
Schedule: scripts/install_tasks.ps1 registers it with pythonw.exe, so no console window ever opens.
"""
from __future__ import annotations

import json
import os
import time
import traceback
from datetime import datetime
from pathlib import Path

from copilot import db

STEPS = ("backup", "jobs_fetch", "jobs_score", "topics_refresh", "daily_draft", "reminders")


class Locked(Exception):
    pass


class Runner:
    def __init__(self, db_path: Path, root: Path, today: str | None = None, sleep=time.sleep):
        self.db_path, self.root = Path(db_path), Path(root)
        self.today = today or datetime.now().strftime("%Y-%m-%d")
        self.ops = self.db_path.parent / "ops"
        self.ops.mkdir(parents=True, exist_ok=True)
        (self.root / "logs").mkdir(exist_ok=True)
        self.state_path = self.ops / f"state-{self.today}.json"
        self.log_path = self.root / "logs" / f"daily-{self.today}.jsonl"
        self.lock = self.ops / "daily.lock"
        self.sleep = sleep
        self.state = json.loads(self.state_path.read_text(encoding="utf-8")) if self.state_path.exists() else {"done": {}}

    def log(self, event: str, **kw):
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"at": datetime.now().isoformat(timespec="seconds"), "event": event, **kw},
                               ensure_ascii=False, default=str) + "\n")

    def _save(self):
        self.state_path.write_text(json.dumps(self.state, ensure_ascii=False, indent=1, default=str), encoding="utf-8")

    def acquire(self):
        if self.lock.exists() and time.time() - self.lock.stat().st_mtime < 3 * 3600:
            raise Locked(f"another daily run holds {self.lock}")
        self.lock.write_text(str(os.getpid()), encoding="utf-8")

    def release(self):
        self.lock.unlink(missing_ok=True)

    # ------------------------------------------------------------ steps
    def step_backup(self, conn):
        folder = self.db_path.parent / "backups"
        dest = db.backup(conn, folder / f"copilot-{datetime.now():%Y%m%d-%H%M%S}.db")
        return {"file": dest.name, "pruned": len(db.prune_backups(folder))}

    def step_jobs_fetch(self, conn):
        from copilot.jobs import service as JS
        rows = JS.fetch_all(conn)
        return {"companies": len(rows), "failed": [r.company for r in rows if r.status != "ok"][:20],
                "fetched": sum(r.fetched for r in rows), "new": sum(r.new for r in rows), "closed": sum(r.closed for r in rows)}

    def step_jobs_score(self, conn):
        from copilot.jobs import service as JS
        return {"scored": JS.parse_and_score(conn)}

    def step_topics_refresh(self, conn):
        from copilot.content import topics as TP
        return TP.refresh(conn)

    def step_daily_draft(self, conn):
        """At most `ops.daily_drafts` (default 0 = off) new drafts per day from the best unused topic idea."""
        from copilot import settings as S
        n = int(S.get(conn, "ops").get("daily_drafts", 0) or 0)
        if n <= 0:
            return {"skipped": "ops.daily_drafts is 0 (enable in settings)"}
        from copilot.content import pipeline as PL
        from copilot.content import service as CS
        gate, label = CS.public_gate(conn)
        if label.startswith("mock"):
            return {"skipped": f"content provider is {label}; not generating mock drafts automatically"}
        made = []
        for idea in conn.execute("SELECT id, title FROM topic_idea WHERE status='new' ORDER BY score DESC, id LIMIT ?", (n,)):
            r = PL.generate(conn, idea["title"], gate, cache_dir=self.db_path.parent / "cache" / "sources",
                            image_dir=self.db_path.parent / "images", pillar="daily (auto, needs review)")
            conn.execute("UPDATE topic_idea SET status='used' WHERE id=?", (idea["id"],))
            conn.commit()
            made.append({"post_id": r["post_id"], "state": r["state"], "cost_usd": r["cost_usd"]})
        return {"drafts": made, "provider": label}

    def step_reminders(self, conn):
        rows = conn.execute("SELECT id FROM post WHERE state IN ('approved','scheduled')").fetchall()
        review = conn.execute("SELECT COUNT(*) FROM post WHERE state='in_review'").fetchone()[0]
        return {"approved_waiting": len(rows), "in_review": review,
                "note": "open http://127.0.0.1:8000/content — nothing is published automatically"}

    # ------------------------------------------------------------ run
    def run(self, steps=STEPS, retries: int = 2, force: bool = False) -> dict:
        self.acquire()
        t0 = time.time()
        self.log("start", steps=list(steps), pid=os.getpid())
        summary = {}
        try:
            for name in steps:
                if not force and name in self.state["done"]:
                    summary[name] = {"skipped": "already done today"}
                    continue
                for attempt in range(retries + 1):
                    conn = db.connect(self.db_path)
                    s0 = time.time()
                    try:
                        res = getattr(self, f"step_{name}")(conn)
                        conn.commit()
                        res = {"ok": True, "seconds": round(time.time() - s0, 1), "result": res}
                        self.state["done"][name] = res
                        self._save()
                        self.log("step_ok", step=name, attempt=attempt, **res)
                        summary[name] = res
                        break
                    except Exception as e:  # noqa: BLE001
                        conn.rollback()
                        self.log("step_error", step=name, attempt=attempt, error=f"{type(e).__name__}: {e}"[:500],
                                 trace=traceback.format_exc(limit=3)[-1500:])
                        summary[name] = {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}
                        if attempt < retries:
                            self.sleep(min(60, 5 * 2 ** attempt))
                    finally:
                        conn.close()
        finally:
            self.release()
            self.log("end", seconds=round(time.time() - t0, 1))
        return summary
