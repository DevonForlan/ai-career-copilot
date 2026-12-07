"""Routes added after the Phase 1-5 build (insights, coach, premium, integrations, apply package,
topic ideas, post extras/images, resume import, denylist review). Registered from create_app().

Same rules as app.py: local only, every state change is an explicit click, nothing is posted, applied for,
or sent. The only outbound calls are public ATS/RSS fetches and (if the user chose it) the LLM provider
behind EgressGate with public data.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

from fastapi import Form, Request
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, Response

from copilot import settings as S
from copilot.apply import cover_letter as CL
from copilot.coach import interview as IV
from copilot.content import extras as X
from copilot.content import service as CS
from copilot.content import topics as TP
from copilot.content import workflow as W
from copilot.insights import service as IN
from copilot.integrations import service as IG
from copilot.jobs import service as JS
from copilot.kb import denylist_candidates as DC
from copilot.kb import resume_import as RI
from copilot.premium import service as PR
from copilot.tracker import email_classifier as E
from copilot.tracker import service as TS

ZH = {
    # application status
    "discovered": "已發現", "interested": "有興趣", "shortlisted": "候選", "preparing": "準備中", "applied": "已投遞",
    "recruiter_replied": "招募回覆", "screening": "初篩", "interviewing": "面試中", "technical_interview": "技術面試",
    "final_interview": "最終面試", "offer": "錄取", "rejected": "未錄取", "withdrawn": "已撤回",
    # triage
    "new": "新", "ignored": "忽略", "applying": "應徵中",
    # post states
    "idea": "構想", "researching": "研究中", "brief_ready": "研究摘要完成", "drafting": "草稿中", "in_review": "審查中",
    "changes_requested": "要求修改", "approved": "已核准", "scheduled": "已排程", "publishing": "發布中",
    "published": "已發布", "failed": "失敗", "archived": "封存",
    # KB
    "verified": "已驗證", "self_reported": "自填", "unverified": "未驗證", "public": "公開", "personal": "個人",
    "private": "私人", "confidential": "機密", "secret": "極機密", "expert": "專家", "proficient": "熟練",
    "working": "可工作", "learning": "學習中", "profile": "個人檔案", "goal": "目標", "education": "學歷",
    "experience": "經歷", "achievement": "成就", "project": "專案", "skill": "技能", "certification": "證照",
    "language": "語言", "story": "故事 (STAR)", "writing_sample": "寫作樣本", "note": "筆記",
    # visa
    "CONFIRMED_AVAILABLE": "明確提供擔保", "CONFIRMED_UNAVAILABLE": "明確不擔保", "NOT_SPECIFIED": "未說明",
    # labels / misc
    "good": "適合", "maybe": "也許", "bad": "不適合", "grant": "月配額", "used": "使用", "refund": "退回",
    "expired": "過期", "adjust": "調整", "behavioral": "行為題", "technical": "技術題", "company": "公司題",
    "demand": "職缺需求", "feed": "RSS 來源", "manual": "手動",
}


def register(app, *, tpl, conn, page, back, db_path):
    tpl.env.filters["zh"] = lambda v: ZH.get(v, v) if isinstance(v, str) else v
    data_dir = Path(db_path).parent
    out_root = data_dir.parent / "output" if data_dir.name == "data" else data_dir / "output"

    def run(fn, ok_url, ok_msg, err_url=None):
        c = conn()
        try:
            c.execute("BEGIN")
            res = fn(c)
            c.execute("COMMIT")
        except Exception as e:  # noqa: BLE001 — show the reason to the user
            c.execute("ROLLBACK")
            return back(err_url or (ok_url if isinstance(ok_url, str) else "/"), err=f"{type(e).__name__}: {e}")
        finally:
            c.close()
        return back(ok_url(res) if callable(ok_url) else ok_url, msg=ok_msg(res) if callable(ok_msg) else ok_msg)

    # ------------------------------------------------------------ insights + calibration + courses
    @app.get("/insights", response_class=HTMLResponse)
    def insights(request: Request, min_score: float = 0):
        c = conn()
        return page(request, "insights.html", _conn=c, m=IN.market(c, min_score), min_score=min_score,
                    courses=IN.recommend_courses(c), cal=IN.calibration(c), queue=IN.labeling_queue(c, 12),
                    funnel=TS.funnel(c), timeline=IN.funnel_timeline(c))

    @app.post("/jobs/{job_id}/label")
    def job_label(job_id: int, label: str = Form(...), reason: str = Form(""), next: str = Form("/insights#calibration")):
        if label not in ("good", "maybe", "bad"):
            return back(next, err="未知標籤")
        if not next.startswith("/"):
            next = "/insights"
        return run(lambda c: IN.label(c, job_id, label, reason), next, f"已標註為「{ZH[label]}」")

    # ------------------------------------------------------------ interview coach
    @app.get("/coach", response_class=HTMLResponse)
    def coach(request: Request, job_id: int | None = None):
        c = conn()
        job, facts = None, []
        if job_id:
            d = JS.job_detail(c, job_id)
            if d:
                job, facts = d["job"], d["facts"]
        country = (job or {}).get("location") or "this country"
        return page(request, "coach.html", _conn=c, job=job, qs=IV.questions(job, facts, country),
                    jobs=JS.list_jobs(c, min_score=50, limit=30), history=IV.history(c), courses=IN.recommend_courses(c))

    @app.post("/coach/answer")
    def coach_answer(question: str = Form(...), answer: str = Form(...), category: str = Form("behavioral"),
                     job_id: str = Form("")):
        jid = int(job_id) if job_id.strip().isdigit() else None
        url = f"/coach?job_id={jid}" if jid else "/coach"
        return run(lambda c: IV.save(c, jid, category, question, answer), url,
                   lambda r: f"已評分：{r[1]['score']} 分（規則式回饋，不經過 LLM）")

    # ------------------------------------------------------------ premium / inmail
    @app.get("/premium", response_class=HTMLResponse)
    def premium(request: Request):
        c = conn()
        return page(request, "premium.html", _conn=c, plan=PR.plan(c), plans=PR.PLANS, balance=PR.balance(c),
                    ledger=PR.ledger(c), insights=PR.insights(c), check_url=PR.CHECK_URL, api_note=PR.API_NOTE,
                    apps=TS.list_apps(c), today=date.today().isoformat())

    @app.post("/premium/plan")
    def premium_plan(plan: str = Form("unset")):
        if plan not in PR.PLANS:
            return back("/premium", err="未知方案")
        return run(lambda c: S.update(c, "linkedin", plan=plan), "/premium", "方案已儲存（請以 LinkedIn 官方頁面為準）")

    @app.post("/premium/inmail")
    def premium_inmail(kind: str = Form(...), amount: int = Form(1), occurred_on: str = Form(""), note: str = Form(""),
                       application_id: str = Form("")):
        aid = int(application_id) if application_id.strip().isdigit() else None
        return run(lambda c: PR.record(c, kind, amount, occurred_on or None, note, aid), "/premium", "已記錄")

    @app.post("/premium/grant")
    def premium_grant():
        return run(PR.grant_this_month, "/premium",
                   lambda r: "方案未設定，無法自動加入月配額" if r is None else ("本月已加過或已達累積上限" if r == 0 else "已加入本月配額"))

    @app.post("/premium/insight")
    def premium_insight(kind: str = Form("note"), subject: str = Form(""), note: str = Form(""), job_id: str = Form("")):
        jid = int(job_id) if job_id.strip().isdigit() else None
        return run(lambda c: PR.add_insight(c, kind, subject, note, jid), "/premium", "已記錄")

    # ------------------------------------------------------------ integrations (centralised status)
    @app.get("/integrations", response_class=HTMLResponse)
    def integrations(request: Request, bitlocker: int = 0):
        c = conn()
        inbox = [dict(m, result=E.classify(m["subject"], m["body"])) for m in IG.MOCK_INBOX]
        return page(request, "integrations.html", _conn=c, rows=IG.status(c, bool(bitlocker)), cal=IG.entries(c),
                    apps=TS.list_apps(c), inbox=inbox, candidates=DC.pending(),
                    providers=S.get(c, "providers"), feeds=S.get(c, "feeds")["urls"],
                    resume_runs=[dict(r) for r in c.execute(
                        "SELECT id, file_name, imported_at FROM import_run WHERE kind='resume' ORDER BY id DESC LIMIT 10")])

    @app.post("/integrations/calendar")
    def cal_add(title: str = Form(...), starts_at: str = Form(...), minutes: int = Form(60), location: str = Form(""),
                notes: str = Form(""), application_id: str = Form("")):
        aid = int(application_id) if application_id.strip().isdigit() else None
        return run(lambda c: IG.add_entry(c, aid, title, starts_at, minutes, location, notes), "/integrations",
                   "已新增；下載 .ics 後自行匯入行事曆（不會發送邀請）")

    @app.get("/integrations/calendar/{eid}.ics")
    def cal_ics(eid: int):
        c = conn()
        r = c.execute("SELECT * FROM calendar_entry WHERE id=?", (eid,)).fetchone()
        c.close()
        if not r:
            return PlainTextResponse("not found", status_code=404)
        return Response(IG.ics(dict(r)), media_type="text/calendar",
                        headers={"Content-Disposition": f'attachment; filename="interview-{eid}.ics"'})

    @app.post("/integrations/feeds")
    def feeds_save(urls: str = Form("")):
        lst = [u.strip() for u in urls.splitlines() if u.strip().startswith("https://")]
        return run(lambda c: S.put(c, "feeds", {"urls": lst}), "/integrations", f"已儲存 {len(lst)} 個 RSS 來源")

    @app.post("/integrations/llm-test")
    def llm_test():
        """One tiny call with a fixed public sentence, to prove the configured provider works."""
        from copilot.providers.llm import LLMRequest
        c = conn()
        try:
            g, label = CS.gate(c)
            r = g.complete(LLMRequest("smoke_test", "You are terse.", "Public test: reply with the single word OK.",
                                      max_tokens=20, data_level="public"))
            cost = f"，費用 ${r.cost_usd:.5f}" if r.cost_usd is not None else ""
            return back("/integrations", msg=f"{label} 回應：{r.text[:60]}{cost}")
        except Exception as e:  # noqa: BLE001
            return back("/integrations", err=f"{type(e).__name__}: {e}"[:300])
        finally:
            c.close()

    # ------------------------------------------------------------ resume import + denylist review
    @app.post("/kb/import-resumes")
    def kb_import_resumes(folder: str = Form(...)):
        p = Path(folder.strip().strip('"'))
        files = RI.find_resumes(p) if p.is_dir() else ([p] if p.is_file() and p.suffix.lower() in RI.SUPPORTED else [])
        if not files:
            return back("/integrations", err="找不到 .docx/.pdf/.txt/.md 履歷檔")
        c = conn()
        try:                                       # import_resume manages its own transaction
            reps = [RI.import_resume(c, RI.stage(x)) for x in files]
        except Exception as e:  # noqa: BLE001
            return back("/integrations", err=f"{type(e).__name__}: {e}")
        finally:
            c.close()
        return back("/kb?verification=unverified",
                    msg=f"匯入 {len(files)} 個檔案：新增 {sum(r.created for r in reps)} 筆、重複略過 "
                        f"{sum(r.duplicates for r in reps)} 筆；全部為「未驗證、私人」，請逐筆檢查")

    @app.post("/settings/denylist/candidates")
    def denylist_candidates(accept: list[str] = Form([]), reject: list[str] = Form([])):
        n = DC.decide(accept, reject)
        return back("/integrations", msg=f"已加入 denylist {n} 個詞；拒絕 {len(reject)} 個")

    # ------------------------------------------------------------ cover letter + application package
    @app.get("/apply/{job_id}", response_class=HTMLResponse)
    def apply_page(request: Request, job_id: int, letter: int | None = None):
        c = conn()
        d = JS.job_detail(c, job_id)
        if not d:
            c.close()
            return PlainTextResponse("not found", status_code=404)
        letters = CL.for_job(c, job_id)
        cur = CL.get(c, letter or letters[0]["id"]) if letters else None
        return page(request, "apply.html", _conn=c, d=d, letters=letters, letter=cur)

    @app.post("/apply/{job_id}/letter")
    def apply_letter(job_id: int):
        return run(lambda c: CL.draft(c, job_id), lambda r: f"/apply/{job_id}?letter={r['id']}",
                   "求職信草稿已產生（模板 + 知識庫證據；不經過外部 LLM）", err_url=f"/apply/{job_id}")

    @app.post("/apply/{job_id}/letter/{lid}/edit")
    def apply_letter_edit(job_id: int, lid: int, text: str = Form(...)):
        return run(lambda c: CL.update_text(c, lid, text), f"/apply/{job_id}?letter={lid}",
                   lambda u: "已儲存" + (f"；注意：無依據的數字/技能 {', '.join(u)}" if u else ""))

    @app.post("/apply/{job_id}/package")
    def apply_package(job_id: int, letter_id: str = Form("")):
        c = conn()
        try:
            c.execute("BEGIN")
            z = CL.package(c, job_id, int(letter_id) if letter_id.strip().isdigit() else None,
                           out_dir=out_root / "applications", resume_dir=out_root / "resumes")
            c.execute("COMMIT")
        except Exception as e:  # noqa: BLE001
            c.execute("ROLLBACK")
            return back(f"/apply/{job_id}", err=f"{type(e).__name__}: {e}")
        finally:
            c.close()
        return FileResponse(z, filename=z.name, media_type="application/zip")

    # ------------------------------------------------------------ topic ideas
    @app.get("/content/ideas", response_class=HTMLResponse)
    def ideas(request: Request):
        c = conn()
        return page(request, "ideas.html", _conn=c, ideas=TP.list_ideas(c), used=TP.list_ideas(c, "used", 15))

    @app.post("/content/ideas/refresh")
    def ideas_refresh():
        c = conn()
        try:
            r = TP.refresh(c)
        finally:
            c.close()
        msg = f"新增 {r['new']} 個題目（看到 {r['seen']} 個）"
        return back("/content/ideas", msg=msg + ("；部分來源失敗：" + " | ".join(r["errors"]) if r["errors"] else ""))

    @app.post("/content/ideas/{iid}/use")
    def ideas_use(iid: int):
        c = conn()
        try:
            pid = TP.use(c, iid)
        except Exception as e:  # noqa: BLE001
            return back("/content/ideas", err=str(e))
        finally:
            c.close()
        return back(f"/content/{pid}", msg="已建立貼文；來源（若有）已加入，請再補充來源後執行研究")

    @app.post("/content/ideas/{iid}/dismiss")
    def ideas_dismiss(iid: int):
        return run(lambda c: TP.dismiss(c, iid), "/content/ideas", "已略過")

    # ------------------------------------------------------------ post extras + image
    @app.post("/content/{post_id}/extras")
    def post_extras(post_id: int):
        return run(lambda c: X.refresh(c, post_id), f"/content/{post_id}", "已更新 hashtags 與建議時間")

    @app.post("/content/{post_id}/hashtags")
    def post_hashtags(post_id: int, tags: str = Form("")):
        return run(lambda c: X.set_hashtags(c, post_id, tags), f"/content/{post_id}", "hashtags 已儲存")

    @app.post("/content/{post_id}/translate")
    def post_translate(post_id: int):
        c = conn()
        try:
            g, label = CS.gate(c)
            X.translate_zh(c, post_id, g)
        except Exception as e:  # noqa: BLE001
            return back(f"/content/{post_id}", err=f"{type(e).__name__}: {e}")
        finally:
            c.close()
        return back(f"/content/{post_id}", msg=f"中文對照已產生（{label}）")

    @app.post("/content/{post_id}/image")
    def post_image(post_id: int, data_url: str = Form(...), alt: str = Form("")):
        return run(lambda c: X.save_image_data_url(c, post_id, data_url, alt, data_dir / X.IMAGE_DIR_NAME),
                   f"/content/{post_id}", "圖片已附加（核准時會一併綁定）")

    @app.post("/content/{post_id}/image/remove")
    def post_image_remove(post_id: int):
        return run(lambda c: X.remove_image(c, post_id), f"/content/{post_id}", "已移除圖片")

    @app.get("/content/{post_id}/image.png")
    def post_image_png(post_id: int):
        c = conn()
        try:
            img = X.get(W.get_post(c, post_id)).get("image")
        finally:
            c.close()
        if not img or not Path(img["path"]).exists():
            return PlainTextResponse("no image", status_code=404)
        return FileResponse(img["path"], media_type="image/png")

    @app.get("/content/{post_id}/extras-panel", response_class=HTMLResponse)
    def post_extras_panel(request: Request, post_id: int):
        c = conn()
        post = W.get_post(c, post_id)
        return page(request, "_post_extras.html", _conn=c, post=post, ex=X.get(post),
                    editable=post["state"] not in X.NOT_EDITABLE)

    # "/content/{post_id}" (registered earlier in app.py) would swallow "/content/ideas" — Starlette matches
    # in order and does not fall through on int validation. Put the literal paths first.
    app.router.routes.sort(key=lambda r: 0 if getattr(r, "path", "").startswith("/content/ideas") else 1)
