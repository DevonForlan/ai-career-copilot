"""Round-4 routes: one-click topic → full review draft (background job with progress / cancel / retry),
KB de-duplication review queue, Master Resume build, operations page (daily run, status labels, guide).

Same rules as the rest of the app: localhost only, every state change is an explicit click, nothing is posted,
applied for, sent or bought. Background jobs run in a thread with their own DB connection.
"""
from __future__ import annotations

import json
import threading
import time
import uuid
from pathlib import Path

from fastapi import Form, Request
from fastapi.responses import HTMLResponse

from copilot import settings as S

JOBS: dict[str, dict] = {}          # in-memory registry of background jobs (single local user)
_LOCK = threading.Lock()


def _start(kind: str, target, **meta) -> str:
    jid = uuid.uuid4().hex[:10]
    job = {"id": jid, "kind": kind, "state": "running", "steps": [], "started": time.time(), "cancel": False,
           "result": None, "error": None, **meta}
    with _LOCK:
        JOBS[jid] = job

    def wrapper():
        try:
            job["result"] = target(job)
            job["state"] = "cancelled" if job["cancel"] else "done"
        except Exception as e:  # noqa: BLE001
            job["state"] = "cancelled" if type(e).__name__ == "Cancelled" else "failed"
            job["error"] = f"{type(e).__name__}: {e}"[:500]
        job["ended"] = time.time()
    threading.Thread(target=wrapper, daemon=True, name=f"copilot-{kind}-{jid}").start()
    return jid


def status_labels(conn) -> list[dict]:
    """One place that says what is REAL, MOCK, NOT AUTHORISED or PENDING — never inferred as success."""
    import shutil
    from copilot import secrets
    p = S.get(conn, "providers")
    content = p.get("content_llm", "claude_cli")
    cli = bool(shutil.which("claude"))
    try:
        li = secrets.token_info(conn, "linkedin")
        li_ok = bool(li)
    except Exception:  # noqa: BLE001
        li_ok = False
    jobs = conn.execute("SELECT COUNT(*), MAX(last_seen_at) FROM job WHERE closed_at IS NULL").fetchone()
    export = conn.execute("SELECT COUNT(*) FROM import_run WHERE kind='linkedin_export'").fetchone()[0]
    return [
        {"name": "職缺 ATS 公開 API（Greenhouse/Lever/Ashby）", "status": "real" if jobs[0] else "pending",
         "detail": f"{jobs[0]} 筆開放職缺；最後抓取 {jobs[1] or '—'}"},
        {"name": "內容產生（公開資料）", "status": "real" if content == "claude_cli" and cli else "mock",
         "detail": f"content_llm={content}；Claude Code CLI {'已安裝' if cli else '未找到'}；只送公開來源"},
        {"name": "私人資料 AI（履歷/求職信）", "status": "mock" if p.get("llm") == "mock" else "real",
         "detail": f"llm={p.get('llm')}（私人資料不送外部 LLM；本機規則或 Ollama）"},
        {"name": "LinkedIn 發文 / 圖片上傳", "status": "real" if li_ok else "unauthorized",
         "detail": "未授權：僅 dry run 與手動複製發布" if not li_ok else "已授權；仍需每篇人工核准與確認碼"},
        {"name": "LinkedIn 官方資料匯出", "status": "real" if export else "pending",
         "detail": "已匯入" if export else "等待你下載官方匯出 zip（O-01）"},
        {"name": "Gmail", "status": "mock", "detail": "合成信件；真實整合需你建立 Google Cloud 專案"},
        {"name": "行事曆", "status": "real", "detail": ".ics 匯出（本機檔案，無帳號連線）"},
        {"name": "履歷 OCR", "status": "real", "detail": "Windows 內建 OCR（本機）；低信心行會標示"},
        {"name": "知識庫去重", "status": "real", "detail": "本機多語 embedding + 規則；合併可復原"},
    ]


def register(app, *, tpl, conn, page, back, db_path):
    data_dir = Path(db_path).parent
    root = data_dir.parent if data_dir.name == "data" else data_dir

    # ------------------------------------------------------------ one-click pipeline
    def pipeline_job(topic: str | None, post_id: int | None):
        def target(job):
            from copilot import db
            from copilot.content import pipeline as PL
            from copilot.content import service as CS
            c = db.connect(db_path)
            try:
                gate, label = CS.public_gate(c)
                job["provider"] = label
                r = PL.generate(c, topic or "", gate, cache_dir=data_dir / "cache" / "sources",
                                image_dir=data_dir / "images", post_id=post_id,
                                progress=lambda s: job["steps"].append({"step": s, "t": round(time.time() - job["started"], 1)}),
                                cancelled=lambda: job["cancel"])
                c.commit()
                job["post_id"] = r["post_id"]
                return {"post_id": r["post_id"], "cost_usd": r["cost_usd"], "state": r["state"],
                        "passed": r["review"].get("passed")}
            except Exception:
                c.rollback()
                raise
            finally:
                c.close()
        return target

    @app.post("/content/auto")
    def content_auto(topic: str = Form(""), idea_id: int = Form(0)):
        c = conn()
        try:
            if idea_id:
                row = c.execute("SELECT title FROM topic_idea WHERE id=?", (idea_id,)).fetchone()
                if not row:
                    return back("/content/ideas", err="找不到題目")
                topic = row["title"]
                c.execute("UPDATE topic_idea SET status='used' WHERE id=?", (idea_id,))
                c.commit()
        finally:
            c.close()
        topic = topic.strip()
        if not topic or len(topic) > 200:
            return back("/content/ideas", err="請輸入 1–200 字的主題")
        jid = _start("pipeline", pipeline_job(topic, None), topic=topic)
        return back(f"/tasks/{jid}", msg="已在背景開始：搜尋來源 → 研究 → 草稿 → 查核 → 圖 → 審查")

    @app.post("/content/{post_id}/auto")
    def content_auto_resume(post_id: int):
        jid = _start("pipeline", pipeline_job(None, post_id), topic=f"post #{post_id}", post_id=post_id)
        return back(f"/tasks/{jid}", msg="已在背景續跑（已完成的步驟會略過）")

    @app.get("/tasks/{jid}", response_class=HTMLResponse)
    def task_page(request: Request, jid: str):
        return page(request, "task.html", job=JOBS.get(jid), jid=jid)

    @app.get("/tasks/{jid}/panel", response_class=HTMLResponse)
    def task_panel(request: Request, jid: str):
        return tpl.TemplateResponse(request, "_task_panel.html", {"job": JOBS.get(jid), "jid": jid})

    @app.post("/tasks/{jid}/cancel")
    def task_cancel(jid: str):
        if jid in JOBS:
            JOBS[jid]["cancel"] = True
        return back(f"/tasks/{jid}", msg="已要求取消（目前步驟結束後停止）")

    @app.post("/tasks/{jid}/retry")
    def task_retry(jid: str):
        job = JOBS.get(jid)
        if not job or job["kind"] != "pipeline":
            return back("/ops", err="找不到工作")
        if job.get("post_id"):
            return content_auto_resume(job["post_id"])
        new = _start("pipeline", pipeline_job(job["topic"], None), topic=job["topic"])
        return back(f"/tasks/{new}", msg="已重試")

    # ------------------------------------------------------------ KB de-duplication
    @app.get("/kb/dedupe", response_class=HTMLResponse)
    def kb_dedupe(request: Request, status: str = ""):
        from copilot.kb import dedupe as DD
        c = conn()
        return page(request, "dedupe.html", _conn=c, queue=DD.queue(c, status or None), status=status,
                    counts={r[0]: r[1] for r in c.execute("SELECT status, COUNT(*) FROM kb_merge GROUP BY status")})

    @app.post("/kb/dedupe/run")
    def kb_dedupe_run():
        from copilot.kb import dedupe as DD
        c = conn()
        try:
            r = DD.run(c, data_dir / "cache" / "models")
        finally:
            c.close()
        return back("/kb/dedupe", msg=f"方法 {r['method']}：{r['pairs']} 組；自動合併（高信心、可復原）{r['auto_applied_high_confidence']}；待審 {r['to_review']}")

    @app.post("/kb/dedupe/{mid}/{action}")
    def kb_dedupe_decide(mid: int, action: str):
        from copilot.kb import dedupe as DD
        if action not in ("apply", "reject", "undo"):
            return back("/kb/dedupe", err="未知動作")
        c = conn()
        try:
            DD.decide(c, mid, action)
        except Exception as e:  # noqa: BLE001
            return back("/kb/dedupe", err=str(e))
        finally:
            c.close()
        return back("/kb/dedupe", msg={"apply": "已合併（可復原）", "reject": "已標記為不同紀錄", "undo": "已復原"}[action])

    # ------------------------------------------------------------ Master Resume
    @app.get("/resume/master", response_class=HTMLResponse)
    def master_page(request: Request):
        from copilot.resume import master as M
        c = conn()
        out = root / "private" / "master_resume"
        ats = json.loads((out / "ats_report.json").read_text(encoding="utf-8")) if (out / "ats_report.json").exists() else None
        return page(request, "master.html", _conn=c, years=M.years(c), matrix=M.skill_matrix(c), evidence=M.evidence_table(c),
                    ats=ats, out=str(out), files=sorted(p.name for p in out.glob("master_*")) if out.exists() else [])

    @app.post("/resume/master/build")
    def master_build():
        from copilot.resume import master as M
        from copilot.resume import service as RS
        c = conn()
        try:
            r = M.build(c, root / "private" / "master_resume", RS.header(c))
        except Exception as e:  # noqa: BLE001
            return back("/resume/master", err=f"{type(e).__name__}: {e}")
        finally:
            c.close()
        ok = all(v["passed"] for v in r["ats"].values())
        return back("/resume/master", msg=f"已產生中英文 DOCX/PDF；ATS 解析測試 {'通過' if ok else '未通過，見下表'}")

    # ------------------------------------------------------------ operations
    @app.get("/ops", response_class=HTMLResponse)
    def ops(request: Request):
        c = conn()
        ops_dir = data_dir / "ops"
        states = sorted(ops_dir.glob("state-*.json"))[-7:] if ops_dir.exists() else []
        runs = [{"day": p.stem[6:], **json.loads(p.read_text(encoding="utf-8"))} for p in reversed(states)]
        logs = sorted((root / "logs").glob("daily-*.jsonl"))
        tail = logs[-1].read_text(encoding="utf-8").splitlines()[-15:] if logs else []
        return page(request, "ops.html", _conn=c, labels=status_labels(c), runs=runs,
                    tail=[json.loads(x) for x in tail], jobs=sorted(JOBS.values(), key=lambda j: -j["started"])[:15],
                    daily_drafts=S.get(c, "ops").get("daily_drafts", 0))

    @app.post("/ops/run")
    def ops_run(steps: str = Form("")):
        from copilot.ops.runner import STEPS, Runner
        chosen = [s for s in steps.split(",") if s in STEPS] or list(STEPS)

        def target(job):
            return Runner(Path(db_path), root).run(chosen, force=True)
        jid = _start("daily", target, topic="daily run: " + ",".join(chosen))
        return back(f"/tasks/{jid}", msg="每日流程已在背景執行（不會發文/投遞/寄信）")

    @app.post("/ops/settings")
    def ops_settings(daily_drafts: int = Form(0)):
        c = conn()
        try:
            S.put(c, "ops", {"daily_drafts": max(0, min(3, daily_drafts))})
            c.commit()
        finally:
            c.close()
        return back("/ops", msg="已儲存")
