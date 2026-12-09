"""Local web dashboard (FastAPI + Jinja2 + HTMX). Bound to 127.0.0.1 only — see start.bat.

Security gates (SECURITY_DESIGN.md):
  * Host header must be localhost/127.0.0.1 (blocks DNS-rebinding).
  * State-changing requests must come from this origin (blocks cross-site form posts / CSRF from web pages).
  * No route sends anything to LinkedIn except the explicit live-publish click (which needs a real token,
    an approved post and a re-typed confirmation code). No route applies to jobs or sends messages.
"""
from __future__ import annotations

import json
import os
import threading
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote, urlparse

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from copilot import db, secrets, settings as S
from copilot.content import service as CS
from copilot.content import workflow as W
from copilot.jobs import service as JS
from copilot.kb import linkedin_export as LX
from copilot.kb import store
from copilot.publishing import outbox as O
from copilot.publishing import service as PS
from copilot.resume import service as RS
from copilot.tracker import service as TS
from copilot.visuals import dsl

HERE = Path(__file__).parent
ALLOWED_HOSTS = {"127.0.0.1", "localhost"}


def _split_list(s: str) -> list[str]:
    return [x.strip() for x in (s or "").replace("\n", ",").split(",") if x.strip()]


def create_app(db_path: str | Path | None = None) -> FastAPI:
    db_path = Path(db_path or os.getenv("COPILOT_DB") or db.DEFAULT_DB)
    db.connect(db_path).close()                       # run migrations once at startup
    app = FastAPI(title="AI Career Copilot", docs_url=None, redoc_url=None)
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    tpl = Jinja2Templates(directory=HERE / "templates")
    tpl.env.filters["fromjson"] = lambda s: json.loads(s) if s else {}
    tpl.env.filters["tojson_pretty"] = lambda o: json.dumps(o, indent=2, ensure_ascii=False)
    jobs_state = {"running": False, "log": [], "finished_at": None}

    def conn():
        return db.connect(db_path, migrate_db=False)

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        host = (request.headers.get("host") or "").split(":")[0]
        if host not in ALLOWED_HOSTS and host != "testserver":
            return PlainTextResponse("禁止的主機（forbidden host）", status_code=403)
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origin = request.headers.get("origin") or request.headers.get("referer")
            if origin and (urlparse(origin).hostname not in ALLOWED_HOSTS | {"testserver"}):
                return PlainTextResponse("已封鎖跨來源請求（cross-origin request blocked）", status_code=403)
        return await call_next(request)

    def page(request, name, **ctx):
        c = ctx.pop("_conn", None) or conn()
        try:
            ctx.setdefault("msg", request.query_params.get("msg"))
            ctx.setdefault("err", request.query_params.get("err"))
            ctx["nav_llm"] = S.get(c, "providers")["llm"]
            return tpl.TemplateResponse(request, name, ctx)
        finally:
            c.close()

    def back(url, msg=None, err=None):
        sep = "&" if "?" in url else "?"
        if msg:
            url += f"{sep}msg={quote(msg)}"
        elif err:
            url += f"{sep}err={quote(err)}"
        return RedirectResponse(url, status_code=303)

    # ------------------------------------------------------------ dashboard
    @app.get("/", response_class=HTMLResponse)
    def dashboard(request: Request):
        c = conn()
        prefs = S.get(c, "preferences")
        ctx = {
            "kb": store.counts(c), "skills": len(store.list_skills(c)),
            "top_jobs": JS.list_jobs(c, min_score=prefs["min_score_dashboard"], triage=None, limit=10),
            "job_total": c.execute("SELECT COUNT(*) FROM job WHERE closed_at IS NULL").fetchone()[0],
            "companies": c.execute("SELECT COUNT(*) FROM company WHERE status='target'").fetchone()[0],
            "posts": CS.list_posts(c)[:8], "funnel": TS.funnel(c),
            "followups": TS.due_followups(c, date.today().isoformat()),
            "imports": [dict(r) for r in c.execute("SELECT id, kind, file_name, imported_at FROM import_run ORDER BY id DESC LIMIT 3")],
            "prefs_confirmed": prefs.get("_confirmed"), "pub": PS.status(c),
            "reconcile": c.execute("SELECT COUNT(*) FROM outbox WHERE state='needs_reconcile'").fetchone()[0],
        }
        return page(request, "dashboard.html", _conn=c, **ctx)

    # ------------------------------------------------------------ knowledge base
    @app.get("/kb", response_class=HTMLResponse)
    def kb_list(request: Request, kind: str = "", q: str = "", verification: str = ""):
        c = conn()
        items = store.list_items(c, kind or None, q or None, verification or None)
        return page(request, "kb_list.html", _conn=c, items=items, kinds=store.KINDS, kind=kind, q=q,
                    verification=verification, counts=store.counts(c), skills=store.list_skills(c))

    @app.get("/kb/new", response_class=HTMLResponse)
    @app.get("/kb/{item_id}/edit", response_class=HTMLResponse)
    def kb_edit(request: Request, item_id: int | None = None, kind: str = "note", parent_id: int | None = None):
        c = conn()
        item = store.get_item(c, item_id) if item_id else {"kind": kind, "title": "", "body": {}, "parent_id": parent_id,
                                                           "verification": "self_reported", "confidentiality": "private",
                                                           "allowed_for_resume": 0, "allowed_for_public": 0, "allowed_for_llm": 0,
                                                           "evidence_source": ""}
        children = store.list_items(c, parent_id=item_id) if item_id else []
        parents = store.list_items(c, kind="experience") + store.list_items(c, kind="project")
        return page(request, "kb_edit.html", _conn=c, item=item, item_id=item_id, kinds=store.KINDS,
                    levels=store.LEVELS, verifs=store.VERIFICATION, children=children, parents=parents,
                    body_json=json.dumps(item["body"], indent=2, ensure_ascii=False))

    @app.post("/kb/save")
    def kb_save(item_id: int | None = Form(None), kind: str = Form(...), title: str = Form(...), body: str = Form("{}"),
                parent_id: str = Form(""), evidence_source: str = Form(""), verification: str = Form("self_reported"),
                confidentiality: str = Form("private"), allowed_for_resume: bool = Form(False),
                allowed_for_public: bool = Form(False), allowed_for_llm: bool = Form(False)):
        try:
            body_obj = json.loads(body or "{}")
        except json.JSONDecodeError as e:
            return back(f"/kb/{item_id}/edit" if item_id else "/kb/new", err=f"內容不是有效的 JSON 格式：{e}")
        c = conn()
        try:
            iid = store.save_item(c, item_id=item_id, kind=kind, title=title, body=body_obj,
                                  parent_id=int(parent_id) if parent_id else None, evidence_source=evidence_source or None,
                                  verification=verification, confidentiality=confidentiality,
                                  allowed_for_resume=allowed_for_resume, allowed_for_public=allowed_for_public,
                                  allowed_for_llm=allowed_for_llm)
        finally:
            c.close()
        return back(f"/kb/{iid}/edit", msg="已儲存")

    @app.post("/kb/{item_id}/delete")
    def kb_delete(item_id: int):
        c = conn()
        store.delete_item(c, item_id)
        c.close()
        return back("/kb", msg="已刪除")

    @app.post("/kb/skills")
    def kb_skill(skill: str = Form(...), level: str = Form(...), years: str = Form(""), evidence_item: str = Form(""),
                 verification: str = Form("self_reported"), action: str = Form("save")):
        c = conn()
        if action == "delete":
            store.delete_skill(c, skill)
        else:
            store.save_skill(c, skill.strip(), level, float(years) if years else None,
                             int(evidence_item) if evidence_item else None, verification)
        c.close()
        return back("/kb#skills", msg=f"技能 {skill} 已{'刪除' if action == 'delete' else '儲存'}")

    # ---- LinkedIn export import (official archive only; no automation of linkedin.com)
    @app.get("/kb/import", response_class=HTMLResponse)
    def kb_import(request: Request):
        c = conn()
        downloads = Path.home() / "Downloads"
        found = LX.find_archives(downloads) if downloads.exists() else []
        staged = LX.find_archives(LX.STAGE_DIR) if LX.STAGE_DIR.exists() else []
        runs = [dict(r) | {"report": json.loads(r["report"])} for r in
                c.execute("SELECT * FROM import_run WHERE kind='linkedin_export' ORDER BY id DESC LIMIT 5")]
        return page(request, "kb_import.html", _conn=c, found=found, staged=staged, runs=runs, downloads=downloads)

    def _do_import(path: Path):
        staged = LX.stage_archive(path)
        c = conn()
        try:
            rep = LX.import_archive(c, staged)
        finally:
            c.close()
        return rep

    @app.post("/kb/import/path")
    def kb_import_path(path: str = Form(...)):
        p = Path(path.strip().strip('"'))
        if not p.exists() or p.suffix.lower() != ".zip":
            return back("/kb/import", err="找不到檔案，或檔案不是 .zip")
        rep = _do_import(p)
        return back("/kb/import", msg=f"已匯入：新增 {rep.created}、更新 {rep.updated}、略過 {rep.skipped}")

    @app.post("/kb/import/upload")
    async def kb_import_upload(file: UploadFile = File(...)):
        if not file.filename.lower().endswith(".zip"):
            return back("/kb/import", err="請上傳 LinkedIn 的 .zip 封存檔")
        LX.STAGE_DIR.mkdir(parents=True, exist_ok=True)
        dest = LX.STAGE_DIR / Path(file.filename).name
        dest.write_bytes(await file.read())
        rep = _do_import(dest)
        return back("/kb/import", msg=f"已匯入：新增 {rep.created}、更新 {rep.updated}、略過 {rep.skipped}")

    # ------------------------------------------------------------ jobs
    @app.get("/jobs", response_class=HTMLResponse)
    def jobs(request: Request, q: str = "", min_score: str = "", triage: str = "", visa: str = "", hard: int = 0):
        c = conn()
        rows = JS.list_jobs(c, min_score=float(min_score) if min_score else None, include_hard_fail=bool(hard),
                            triage=triage or None, q=q or None, visa=visa or None, limit=300)
        hard_fail_n = c.execute("SELECT COUNT(*) FROM v_job_list WHERE hard_fail IS NOT NULL").fetchone()[0]
        return page(request, "jobs.html", _conn=c, jobs=rows, q=q, min_score=min_score, triage=triage, visa=visa,
                    hard=hard, state=jobs_state, companies=JS.companies(c), hard_fail_n=hard_fail_n)

    def _fetch_worker():
        c = conn()
        try:
            jobs_state["log"] = []
            for res in JS.fetch_all(c, pause=1.0):
                jobs_state["log"].append(f"{res.company}: {res.status} fetched={res.fetched} new={res.new} closed={res.closed}")
            n = JS.parse_and_score(c)
            jobs_state["log"].append(f"已為 {n} 個開放中職缺評分")
        except Exception as e:  # noqa: BLE001
            jobs_state["log"].append(f"錯誤：{type(e).__name__}: {e}")
        finally:
            c.close()
            jobs_state["running"], jobs_state["finished_at"] = False, datetime.now().isoformat(timespec="seconds")

    @app.post("/jobs/fetch")
    def jobs_fetch():
        if not jobs_state["running"]:
            jobs_state["running"] = True
            threading.Thread(target=_fetch_worker, daemon=True).start()
        return back("/jobs", msg="正在背景抓取 — 重新整理頁面即可查看進度")

    @app.get("/jobs/fetch/status", response_class=HTMLResponse)
    def jobs_fetch_status(request: Request):
        return tpl.TemplateResponse(request, "_fetch_status.html", {"state": jobs_state})

    @app.post("/jobs/score")
    def jobs_score():
        c = conn()
        n = JS.parse_and_score(c)
        c.close()
        return back("/jobs", msg=f"已依目前的偏好與技能重新評分 {n} 個職缺")

    @app.post("/jobs/watchlist")
    def jobs_watchlist(path: str = Form("examples/companies.example.yaml"), include_unverified: bool = Form(False)):
        p = Path(path)
        if not p.is_absolute():
            p = db.ROOT / p
        if not p.exists():
            return back("/jobs", err=f"找不到：{p}")
        c = conn()
        n = JS.import_watchlist(c, p, only_verified=not include_unverified)
        c.close()
        return back("/jobs", msg=f"已將 {n} 間公司匯入追蹤清單")

    @app.post("/jobs/manual")
    def jobs_manual(company: str = Form(...), title: str = Form(...), location: str = Form(""), url: str = Form(""),
                    description: str = Form("")):
        c = conn()
        jid = JS.add_manual_job(c, company, title, location, url, description)
        c.close()
        return back(f"/jobs/{jid}", msg="職缺已新增並完成評分")

    @app.get("/jobs/{job_id}", response_class=HTMLResponse)
    def job_detail(request: Request, job_id: int):
        c = conn()
        d = JS.job_detail(c, job_id)
        if not d:
            c.close()
            return back("/jobs", err="找不到職缺")
        app_row = c.execute("SELECT id FROM application WHERE job_id=?", (job_id,)).fetchone()
        return page(request, "job_detail.html", _conn=c, d=d, app_id=app_row["id"] if app_row else None,
                    resumes=RS.versions(c, job_id=job_id))

    @app.post("/jobs/{job_id}/triage")
    def job_triage(request: Request, job_id: int, triage: str = Form(...)):
        if triage not in ("new", "shortlisted", "ignored", "applying"):
            return PlainTextResponse("無效的分類（bad triage）", status_code=400)
        c = conn()
        c.execute("UPDATE job SET triage=? WHERE id=?", (triage, job_id))
        c.close()
        if request.headers.get("hx-request"):
            return HTMLResponse(f'<span class="pill">{triage}</span>')
        return back(f"/jobs/{job_id}", msg=f"已標記為 {triage}")

    # ------------------------------------------------------------ content studio
    @app.get("/content", response_class=HTMLResponse)
    def content(request: Request, state: str = ""):
        c = conn()
        return page(request, "content.html", _conn=c, posts=CS.list_posts(c, state or None), state=state,
                    states=list(W.TRANSITIONS))

    @app.post("/content/new")
    def content_new(topic: str = Form(...), pillar: str = Form(""), post_type: str = Form("")):
        c = conn()
        pid = W.create_post(c, topic.strip(), pillar, post_type)
        c.close()
        return back(f"/content/{pid}", msg="貼文已建立 — 下一步請新增來源")

    @app.get("/content/{post_id}", response_class=HTMLResponse)
    def post_detail(request: Request, post_id: int):
        c = conn()
        try:
            post = dict(W.get_post(c, post_id))
        except KeyError:
            c.close()
            return back("/content", err="找不到貼文")
        visual = json.loads(post["visual_spec"]) if post["visual_spec"] else {}
        src = visual.get("dsl", "")
        rendered = dsl.render(src) if src else {"svg": "", "mermaid": "", "error": ""}
        events = [dict(r) for r in c.execute("SELECT * FROM workflow_event WHERE entity=? ORDER BY id", (f"post:{post_id}",))]
        approved_valid = bool(post["approved_at"]) and post["approved_hash"] == W.text_hash(post["draft"] or "")
        _, llm_label = CS.gate(c)
        return page(request, "post_detail.html", _conn=c, post=post, sources=CS.sources_for(c, post_id),
                    brief=json.loads(post["brief"]) if post["brief"] else None,
                    review=json.loads(post["review"]) if post["review"] else None,
                    dsl_src=src, rendered=rendered, events=events, approved_valid=approved_valid,
                    code=PS.confirm_code(post) if approved_valid else "", pub=PS.status(c), llm_label=llm_label,
                    sample_dsl=SAMPLE_DSL)

    def _post_action(post_id, fn, ok):
        c = conn()
        try:
            fn(c)
            return back(f"/content/{post_id}", msg=ok)
        except Exception as e:  # noqa: BLE001 — surface any step failure to the user
            return back(f"/content/{post_id}", err=f"{type(e).__name__}: {e}")
        finally:
            c.close()

    @app.post("/content/{post_id}/source")
    def post_source(post_id: int, url: str = Form(""), text: str = Form(""), title: str = Form("")):
        return _post_action(post_id, lambda c: CS.add_source(c, post_id, url=url.strip() or None,
                                                             text=text.strip() or None, title=title or None), "已新增來源")

    @app.post("/content/{post_id}/source/{sid}/remove")
    def post_source_rm(post_id: int, sid: int):
        return _post_action(post_id, lambda c: CS.remove_source(c, post_id, sid), "已移除來源")

    @app.post("/content/{post_id}/research")
    def post_research(post_id: int):
        return _post_action(post_id, lambda c: CS.research(c, post_id), "研究摘要已建立")

    @app.post("/content/{post_id}/draft")
    def post_draft(post_id: int, notes: str = Form("")):
        return _post_action(post_id, lambda c: CS.generate_draft(c, post_id, notes=notes), "草稿已產生")

    @app.post("/content/{post_id}/edit")
    def post_edit(post_id: int, draft: str = Form(...)):
        return _post_action(post_id, lambda c: CS.edit_draft(c, post_id, draft.replace("\r\n", "\n")), "草稿已儲存")

    @app.post("/content/{post_id}/review")
    def post_review(post_id: int):
        return _post_action(post_id, lambda c: CS.run_review(c, post_id), "審查完成")

    @app.post("/content/{post_id}/approve")
    def post_approve(post_id: int, acknowledge: bool = Form(False)):
        return _post_action(post_id, lambda c: CS.approve(c, post_id, acknowledge), "已由你核准")

    @app.post("/content/{post_id}/changes")
    def post_changes(post_id: int, note: str = Form("")):
        return _post_action(post_id, lambda c: CS.request_changes(c, post_id, note), "已要求修改")

    @app.post("/content/{post_id}/archive")
    def post_archive(post_id: int):
        return _post_action(post_id, lambda c: W.transition(c, post_id, "archived", "human", "archived"), "已封存")

    @app.post("/content/{post_id}/visual")
    def post_visual(post_id: int, dsl_src: str = Form(...)):
        def save(c):
            spec = dsl.parse(dsl_src)
            c.execute("UPDATE post SET visual_spec=? WHERE id=?", (dsl.to_json(spec, dsl_src), post_id))
        return _post_action(post_id, save, "架構圖已儲存")

    @app.post("/visual/preview", response_class=HTMLResponse)
    def visual_preview(dsl_src: str = Form("")):
        r = dsl.render(dsl_src)
        if r["error"]:
            return HTMLResponse(f'<p class="err">{_esc(r["error"])}</p>')
        return HTMLResponse(f'<div class="svgbox">{r["svg"]}</div>')

    @app.get("/content/{post_id}/visual.svg")
    def post_visual_svg(post_id: int):
        c = conn()
        post = W.get_post(c, post_id)
        c.close()
        r = dsl.render(json.loads(post["visual_spec"])["dsl"]) if post["visual_spec"] else {"svg": ""}
        return HTMLResponse(r["svg"], media_type="image/svg+xml",
                            headers={"Content-Disposition": f'attachment; filename="post-{post_id}.svg"'})

    # ---- publishing
    @app.post("/content/{post_id}/dryrun", response_class=HTMLResponse)
    def post_dryrun(request: Request, post_id: int):
        c = conn()
        try:
            req = PS.dry_run(c, post_id)
        except Exception as e:  # noqa: BLE001
            return HTMLResponse(f'<p class="err">{_esc(str(e))}</p>')
        finally:
            c.close()
        return HTMLResponse('<p class="mock">DRY RUN — 未送出任何內容。</p><pre>'
                            + _esc(json.dumps(req, indent=2, ensure_ascii=False)) + "</pre>")

    @app.post("/content/{post_id}/manual-published")
    def post_manual_published(post_id: int, url: str = Form("")):
        return _post_action(post_id, lambda c: PS.mark_published_manually(c, post_id, url), "已標記為已發布")

    @app.post("/content/{post_id}/publish-live")
    def post_publish_live(post_id: int, code: str = Form(...)):
        c = conn()
        try:
            r = PS.publish_live(c, post_id, code)
            return back(f"/content/{post_id}", msg=f"LinkedIn API 結果：{r['result']} {r.get('external_id') or ''}")
        except Exception as e:  # noqa: BLE001
            return back(f"/content/{post_id}", err=f"{type(e).__name__}: {e}")
        finally:
            c.close()

    @app.get("/outbox", response_class=HTMLResponse)
    def outbox(request: Request):
        c = conn()
        return page(request, "outbox.html", _conn=c, items=PS.outbox_items(c), pub=PS.status(c))

    @app.post("/outbox/{item_id}/reconcile")
    def outbox_reconcile(item_id: int, was_published: str = Form(...), external_id: str = Form("")):
        c = conn()
        try:
            O.resolve_reconcile(c, item_id, was_published == "yes", external_id or None)
        finally:
            c.close()
        return back("/outbox", msg="已確認處理")

    # ---- LinkedIn OAuth (official flow; user signs in on linkedin.com themselves)
    @app.get("/auth/linkedin/start")
    def li_start():
        c = conn()
        try:
            return RedirectResponse(PS.begin_oauth(c), status_code=303)
        except Exception as e:  # noqa: BLE001
            return back("/settings#linkedin", err=str(e))
        finally:
            c.close()

    @app.get("/auth/linkedin/callback")
    def li_callback(code: str = "", state: str = "", error: str = "", error_description: str = ""):
        if error:
            return back("/settings#linkedin", err=f"LinkedIn：{error} {error_description}")
        c = conn()
        try:
            info = PS.finish_oauth(c, code, state)
            return back("/settings#linkedin", msg=f"已連線為 {info['subject']}，到期時間 {info['expires_at']}")
        except Exception as e:  # noqa: BLE001
            return back("/settings#linkedin", err=str(e))
        finally:
            c.close()

    @app.post("/auth/linkedin/disconnect")
    def li_disconnect():
        c = conn()
        PS.disconnect(c)
        c.close()
        return back("/settings#linkedin", msg="LinkedIn token 已刪除")

    # ------------------------------------------------------------ applications + resumes
    @app.get("/apps", response_class=HTMLResponse)
    def apps(request: Request, status: str = ""):
        c = conn()
        return page(request, "apps.html", _conn=c, apps=TS.list_apps(c, status or None), statuses=TS.STATUSES,
                    status=status, funnel=TS.funnel(c), today=date.today().isoformat())

    @app.post("/apps/new")
    def apps_new(company: str = Form(...), title: str = Form(...), url: str = Form(""), status: str = Form("interested"),
                 next_action: str = Form(""), next_action_due: str = Form("")):
        c = conn()
        aid = TS.create(c, company=company, title=title, url=url, status=status, next_action=next_action,
                        next_action_due=next_action_due or None)
        c.close()
        return back(f"/apps/{aid}", msg="已追蹤此應徵（沒有向任何地方送出任何東西）")

    @app.post("/apps/from-job/{job_id}")
    def apps_from_job(job_id: int):
        c = conn()
        aid = TS.from_job(c, job_id)
        c.close()
        return back(f"/apps/{aid}", msg="正在追蹤此職缺（沒有向任何地方送出任何東西）")

    @app.get("/apps/{app_id}", response_class=HTMLResponse)
    def app_detail(request: Request, app_id: int):
        c = conn()
        a = TS.get(c, app_id)
        if not a:
            c.close()
            return back("/apps", err="找不到")
        return page(request, "app_detail.html", _conn=c, a=a, events=TS.events(c, app_id), statuses=TS.STATUSES,
                    resumes=RS.versions(c, application_id=app_id))

    @app.post("/apps/{app_id}/status")
    def app_status(app_id: int, status: str = Form(...), note: str = Form("")):
        c = conn()
        TS.set_status(c, app_id, status, note)
        c.close()
        return back(f"/apps/{app_id}", msg=f"狀態 → {status}")

    @app.post("/apps/{app_id}/update")
    def app_update(app_id: int, url: str = Form(""), notes: str = Form(""), next_action: str = Form(""),
                   next_action_due: str = Form("")):
        c = conn()
        TS.update(c, app_id, url=url, notes=notes, next_action=next_action, next_action_due=next_action_due)
        c.close()
        return back(f"/apps/{app_id}", msg="已儲存")

    @app.post("/apps/{app_id}/delete")
    def app_delete(app_id: int):
        c = conn()
        TS.delete(c, app_id)
        c.close()
        return back("/apps", msg="已刪除")

    @app.post("/apps/{app_id}/email", response_class=HTMLResponse)
    def app_email(request: Request, app_id: int, subject: str = Form(""), body: str = Form(""), apply: str = Form("")):
        c = conn()
        try:
            r = TS.classify_pasted(c, app_id, subject, body, apply=apply == "1")
        finally:
            c.close()
        return tpl.TemplateResponse(request, "_email_result.html", {"r": r, "app_id": app_id, "subject": subject, "body": body})

    @app.post("/resume/build")
    def resume_build(job_id: str = Form(""), application_id: str = Form(""), label: str = Form("")):
        c = conn()
        try:
            r = RS.build(c, int(job_id) if job_id else None, int(application_id) if application_id else None, label,
                         out_dir=db_path.parent / "resumes", pdf=True)
        except Exception as e:  # noqa: BLE001
            return back("/resumes", err=f"{type(e).__name__}: {e}")
        finally:
            c.close()
        return back(f"/resumes/{r['id']}", msg="已根據你的知識庫產生履歷")

    @app.get("/resumes", response_class=HTMLResponse)
    def resumes(request: Request):
        c = conn()
        return page(request, "resumes.html", _conn=c, versions=RS.versions(c), header=RS.header(c))

    @app.get("/resumes/{vid}", response_class=HTMLResponse)
    def resume_view(request: Request, vid: int):
        c = conn()
        v = RS.get_version(c, vid)
        if not v:
            c.close()
            return back("/resumes", err="找不到")
        return page(request, "resume_view.html", _conn=c, v=v)

    @app.get("/resumes/{vid}/download/{fmt}")
    def resume_download(vid: int, fmt: str):
        c = conn()
        v = RS.get_version(c, vid)
        c.close()
        path = {"docx": v and v["docx_path"], "pdf": v and v["pdf_path"]}.get(fmt)
        if fmt == "md" and v:
            return PlainTextResponse(v["content_md"], headers={"Content-Disposition": f'attachment; filename="resume-{vid}.md"'})
        if not path or not Path(path).exists():
            return back(f"/resumes/{vid}", err=f"沒有 {fmt} 檔案")
        return FileResponse(path, filename=Path(path).name)

    # ------------------------------------------------------------ settings
    @app.get("/settings", response_class=HTMLResponse)
    def settings_page(request: Request):
        c = conn()
        try:
            key_status = secrets.status()
            store_err = None
        except secrets.SecretStoreUnavailable as e:
            key_status, store_err = {}, str(e)
        bdir = db_path.parent / "backups"
        backups = sorted(bdir.glob("copilot-*.db"), reverse=True)[:10] if bdir.exists() else []
        return page(request, "settings.html", _conn=c, prefs=S.get(c, "preferences"), profile=S.get(c, "profile"),
                    providers=S.get(c, "providers"), li=S.get(c, "linkedin"), budget=S.get(c, "budget"),
                    header=S.get(c, "resume_header"), denylist="\n".join(S.load_denylist()), key_status=key_status,
                    store_err=store_err, pub=PS.status(c), backups=backups, db_path=db_path)

    @app.post("/settings/preferences")
    def settings_prefs(target_countries: str = Form(""), remote_regions: str = Form(""), target_titles: str = Form(""),
                       exclude_title_keywords: str = Form(""), blocked_companies: str = Form(""),
                       remote_ok: bool = Form(False), remote_from_home_country_ok: bool = Form(False),
                       needs_sponsorship: bool = Form(False), strict_location: bool = Form(False),
                       salary_floor: str = Form(""), salary_currency: str = Form(""), min_score_dashboard: str = Form("65"),
                       total_years: str = Form(""), years_evidence: str = Form("")):
        c = conn()
        S.update(c, "preferences", target_countries=_split_list(target_countries), remote_regions=_split_list(remote_regions),
                 target_titles=_split_list(target_titles),
                 exclude_title_keywords=[k.lower() for k in _split_list(exclude_title_keywords)],
                 blocked_companies=_split_list(blocked_companies), remote_ok=remote_ok,
                 remote_from_home_country_ok=remote_from_home_country_ok, needs_sponsorship=needs_sponsorship,
                 strict_location=strict_location, salary_floor=float(salary_floor) if salary_floor else None,
                 salary_currency=salary_currency or None, min_score_dashboard=float(min_score_dashboard or 65),
                 _confirmed=True)
        S.update(c, "profile", total_years=float(total_years) if total_years else None, years_evidence=years_evidence or None)
        c.close()
        return back("/settings", msg="偏好已儲存 — 請到職缺頁點「全部重新評分」以套用")

    @app.post("/settings/providers")
    def settings_providers(llm: str = Form("mock"), llm_model: str = Form("claude-opus-5-5"),
                           ollama_url: str = Form(""), ollama_model: str = Form(""), claude_cli_model: str = Form(""),
                           per_call_usd: float = Form(0.5), monthly_usd_cap: float = Form(5.0)):
        if llm not in ("mock", "anthropic", "ollama", "claude_cli"):
            return back("/settings", err="未知的 provider")
        c = conn()
        S.update(c, "providers", llm=llm, llm_model=llm_model.strip(), ollama_url=ollama_url.strip(),
                 ollama_model=ollama_model.strip(), claude_cli_model=claude_cli_model.strip(),
                 per_call_usd=max(0.01, min(per_call_usd, 5.0)), monthly_usd_cap=max(0.0, monthly_usd_cap))
        c.close()
        return back("/settings#providers", msg="provider 已儲存")

    @app.post("/settings/secret")
    def settings_secret(name: str = Form(...), value: str = Form(""), action: str = Form("save")):
        if name not in secrets.KNOWN:
            return back("/settings", err="未知的密鑰名稱")
        try:
            if action == "delete":
                secrets.delete(name)
            elif value.strip():
                secrets.set(name, value.strip())
        except secrets.SecretStoreUnavailable as e:
            return back("/settings", err=str(e))
        return back("/settings#keys", msg=f"{name} {'已刪除' if action == 'delete' else '已儲存到 Windows 認證管理員'}")

    @app.post("/settings/linkedin")
    def settings_linkedin(plan: str = Form("unset"), publish_mode: str = Form("click"), api_version: str = Form("202611"),
                          redirect_uri: str = Form("")):
        c = conn()
        from copilot.premium import service as PR
        S.update(c, "linkedin", plan=plan if plan in PR.PLANS else "unset", publish_mode=publish_mode if publish_mode in ("click", "off") else "click",
                 api_version=api_version.strip(), redirect_uri=redirect_uri.strip() or S.DEFAULTS["linkedin"]["redirect_uri"])
        c.close()
        return back("/settings#linkedin", msg="LinkedIn 設定已儲存")

    @app.post("/settings/header")
    def settings_header(name: str = Form(""), location: str = Form(""), email: str = Form(""), linkedin: str = Form(""),
                        github: str = Form("")):
        c = conn()
        S.put(c, "resume_header", {"name": name, "location": location, "email": email, "linkedin": linkedin, "github": github})
        c.close()
        return back("/settings#header", msg="履歷抬頭已儲存（僅存於本機）")

    @app.post("/settings/budget")
    def settings_budget(option: str = Form("unset")):
        c = conn()
        S.update(c, "budget", option=option)
        c.close()
        return back("/settings#budget", msg="預算選項已儲存")

    @app.post("/settings/denylist")
    def settings_denylist(terms: str = Form("")):
        S.save_denylist(terms.splitlines())
        return back("/settings#denylist", msg="封鎖清單已儲存到 private/denylist.txt")

    @app.post("/settings/backup")
    def settings_backup():
        c = conn()
        folder = db_path.parent / "backups"
        dest = db.backup(c, folder / f"copilot-{datetime.now():%Y%m%d-%H%M%S}.db")
        db.prune_backups(folder)
        c.close()
        return back("/settings#backup", msg=f"已寫入備份：{dest.name}")

    @app.get("/healthz")
    def healthz():
        c = conn()
        n = c.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0]
        c.close()
        return JSONResponse({"ok": True, "migrations": n})

    from copilot.web import extra                    # newer pages (insights, coach, premium, integrations, ...)
    extra.register(app, tpl=tpl, conn=conn, page=page, back=back, db_path=db_path)
    from copilot.web import r4
    r4.register(app, tpl=tpl, conn=conn, page=page, back=back, db_path=db_path)
    return app


def _esc(s: str) -> str:
    from html import escape
    return escape(s)


SAMPLE_DSL = """title: Change streams feeding a search index
direction: LR
caption: Resume tokens let the consumer restart without losing events
app[Application](source) -> mongo[MongoDB replica set](store): writes
mongo -> cs[Change stream](stream): oplog events
cs -> idx[Search indexer](service): upserts
"""
