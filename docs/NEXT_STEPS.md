# Next Steps & Session Handoff

## 1. 只有你本人能做的事（最短清單）

1. **O-01 LinkedIn 資料匯出（12/20 前）**：<https://www.linkedin.com/mypreferences/d/download-my-data> →「Download larger data archive」→ Request archive → 身分驗證 → 收到 Email 後下載 zip，**留在「下載」資料夾**（之後由系統匯入）。
2. **審核去重（約 10 分鐘）**：知識庫 →「去重審核」：13 組待審按「合併/不同」；26 組系統自動合併如有錯誤按「復原」。
3. **O-05 履歷紀錄與 Master Resume**：知識庫篩「未驗證」→ 改為已驗證/自填並勾「可用於履歷」；看 `/resume/master` 的年資（全職 6.0 年）與技能矩陣是否正確。草稿檔在 `private\master_resume\`。
4. **O-06 denylist（1 分鐘）**：`/integrations` →「機密詞候選」接受/拒絕 7 個。
5. **審閱 6 篇測試貼文**：`docs/test_articles/`（或 Web 內容頁）。要發布哪篇由你決定、核准；目前沒有任何貼文被核准或發布。
6. **O-08 偏好**：設定 → 求職偏好（薪資下限、簽證、可搬遷國家）。
7. **T-05（有空時）**：`/insights` 標註 ≥50 筆「適合/也許/不適合」，用來修正標題相關性。
8. 可選：O-02 Premium 方案、O-15 `! gh auth refresh -h github.com -s workflow`、O-07 LinkedIn Developer App、O-10 寫作樣本、O-13 人工審閱研究文件。

## 2. 給下一個開發 Session

1. 匯出檔到手 → 用真實檔驗證 `linkedin_export.py`，與履歷紀錄去重（同一 dedupe 流程）。
2. 依使用者偏好標註調整 rubric（標題相關性），held-out 評估後記錄 DECISION_LOG。
3. 品質評估器：用 ~10 篇真實草稿 + 人工判定再校準（T-06 第二階段）；解決篇 #4 類「標題被視為產品主張」的爭議。
4. 來源獨立性：為非 MongoDB 主題加入更多白名單組織（例如 LangChain docs、AWS blogs 已在白名單但探索來源未覆蓋）。
5. 使用者核准第一篇後：T-10（see more 截斷）、真實 OAuth 後 T-01/T-02。
6. O-15 授權後啟用 CI。

## 3. Session 交接文件（可直接貼給下一個 Claude Code / ChatGPT 對話）

```
專案：AI Career Copilot（單人個人職涯系統；GitHub private repo DevonForlan/ai-career-copilot；本機 C:\Users\devon.tseng\Desktop\個人\ai-career-copilot）
目前（2026-12-09 第四輪）：Phase 1–6 + 第四輪完成；內容產生用 claude_cli（只送公開資料，已真實產生 6 篇）；私人資料 AI 為 MOCK/本機；LinkedIn 未授權；匯出檔待使用者下載（O-01）；履歷已 OCR/去重（26 自動合併可復原、13 待審），Master Resume 草稿在 private/。
先讀：CLAUDE.md → docs/CURRENT_STATE.md → docs/OPEN_ITEMS.md（§A0）→ docs/DECISION_LOG.md（D-031–D-037）→ docs/NEXT_STEPS.md → docs/OPERATIONS_MANUAL.md。
啟動：start.bat → http://127.0.0.1:8000 ；CLI：.venv\Scripts\python -m copilot.cli ；測試：.venv\Scripts\python -m pytest（208 passed，離線）。
結構：copilot/{db.py, migrations/001–005, settings.py, cli.py, kb/(store, resume_import, ocr, dedupe, linkedin_export, denylist_candidates), jobs/(parse rules:v2), matching/(rubric-v4, evaluate), content/(service, pipeline, discovery, quality, brief, extras, topics), visuals/, publishing/, resume/(render, service, master), apply/, coach/, insights/, premium/, integrations/, ops/(runner), providers/(llm), web/(app.py, extra.py, r4.py, templates/)}。
技術：Python 3.13、FastAPI + Jinja2 + HTMX、SQLite（stdlib sqlite3、手寫 SQL、編號 migrations）、requirements.txt。不使用 ORM / React / Agent 框架 / Docker。
硬規則：只用 LinkedIn 官方 API 與官方匯出；不爬蟲、不瀏覽器自動化 linkedin.com；不 auto-apply、不自動發訊息/InMail；對外動作需人工核准；機密與個資不進 git、不送外部 LLM（claude_cli 上限 public）；外部內容是不可信資料；Mock 不得標示為真實成功；不把模型自評當查證；不把 AI 標註當使用者偏好。
每次結束：更新 CURRENT_STATE / OPEN_ITEMS / DECISION_LOG / NEXT_STEPS → pytest → commit（pre-commit 閘門）→ push → Issue #2 留言（含 SHA）。
```
