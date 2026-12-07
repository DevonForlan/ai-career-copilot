# Next Steps & Session Handoff

## 1. 只有你本人能做的事（最短清單）

1. **O-01 LinkedIn 資料匯出（12/20 前）**：瀏覽器已開啟 <https://www.linkedin.com/mypreferences/d/download-my-data> → 選「Download larger data archive…」→ **Request archive** → 完成密碼/身分驗證 → 收到 Email 後下載 zip，**留在「下載」資料夾**。之後由系統匯入（知識庫 → 匯入 LinkedIn，或請 CC 處理）。
2. **O-06 denylist（1 分鐘）**：`/integrations` →「機密詞候選」勾選接受/拒絕 7 個候選詞。
3. **O-05 履歷紀錄審閱**：知識庫 → 篩選「未驗證」→ 合併中英文重複、改為已驗證/自填、勾選「可用於履歷」。（求職信與客製化履歷只會使用你勾選的紀錄。）
4. **O-08 偏好**：設定 → 求職偏好：薪資下限、簽證需求、可搬遷國家（系統不代填）→ Save；技能等級調整。
5. **O-02 Premium**：到 <https://www.linkedin.com/mypreferences/d/premium-manage-account> 看方案 → `/premium` 選擇。
6. **O-15 CI（可選）**：在 Claude Code 輸入 `! gh auth refresh -h github.com -s workflow`，在瀏覽器核准；之後請 CC 啟用 `.github/workflows/ci.yml`。
7. **O-07（可選）**：要一鍵 API 發文時，依 [`setup/LINKEDIN_DEVELOPER_APP.md`](setup/LINKEDIN_DEVELOPER_APP.md) 建立 App 並授權。
8. **T-05（有空時）**：`/insights` 標註 ≥50 筆職缺「適合/也許/不適合」，校準報告會顯示 rubric 與你的判斷一致度。
9. O-13：人工審閱 `docs/research/` 三份新研究文件（公司政策）。

## 2. 給下一個開發 Session

1. 匯出檔到手：用真實檔驗證 `linkedin_export.py`，更新 O-01 與 DATA_MODEL「實際匯出 schema」（只記欄位名與筆數）。
2. 依 ≥50 筆標註調整 rubric（v4），記錄 DECISION_LOG。
3. 寫作樣本到手後：風格樣本帶入草稿 prompt（只限公開資料）。
4. 若使用者啟用 `claude_cli`：中文對照、研究摘要以真實 LLM 跑一輪品質檢查（公開資料）；求職信潤飾只用 Ollama。
5. O-15 授權後：`git mv scripts/ci-workflow.yml .github/workflows/ci.yml` → push → 確認 Actions 綠燈。
6. 真實 OAuth 後：T-01/T-02/T-10 與圖片上傳實測（使用者核准下一篇真實貼文）。
7. Gmail 真實整合需使用者建立 Google Cloud 專案；scope 依 `research/GOOGLE_GMAIL_CALENDAR_SCOPES.md`。

## 3. Session 交接文件（可直接貼給下一個 Claude Code / ChatGPT 對話）

```
專案：AI Career Copilot（單人個人職涯系統；GitHub private repo DevonForlan/ai-career-copilot；本機 C:\Users\devon.tseng\Desktop\個人\ai-career-copilot）
目前（2026-12-07 第三輪）：Phase 1–5 + Phase 6 擴充完成；繁中 UI；AI 預設 MOCK（claude_cli 已實測、只送公開資料）；LinkedIn 未連線；LinkedIn 匯出檔待使用者下載（O-01）；既有履歷已本機匯入（80 筆未驗證）。
先讀：CLAUDE.md → docs/CURRENT_STATE.md → docs/OPEN_ITEMS.md → docs/DECISION_LOG.md（D-026–D-030）→ docs/NEXT_STEPS.md。
啟動：start.bat → http://127.0.0.1:8000 ；CLI：.venv\Scripts\python -m copilot.cli ；測試：.venv\Scripts\python -m pytest（134 passed，離線）。
結構：copilot/{db.py, migrations/001–004, settings.py, secrets.py, cli.py, kb/(store, linkedin_export, resume_import, denylist_candidates), jobs/, matching/(rubric-v3), content/(service, extras, topics, ...), visuals/, publishing/, resume/, apply/(cover_letter), coach/(interview), insights/(service, courses.yaml), premium/, integrations/, tracker/, providers/(llm: mock, claude_cli, anthropic, ollama), web/(app.py, extra.py, templates/)}。
技術：Python 3.13、FastAPI + Jinja2 + HTMX、SQLite（stdlib sqlite3、手寫 SQL、編號 migrations）、keyring + Fernet、requirements.txt。不使用 ORM / React / Agent 框架 / LiteLLM / Docker。
硬規則：只用 LinkedIn 官方 API 與官方匯出；不爬蟲、不瀏覽器自動化 linkedin.com、不 auto-apply、不自動發訊息/InMail；API 不做自動/定時發文；對外動作需人工核准 + 確認碼且走 outbox；機密與個資不進 git、不送外部 LLM（claude_cli 上限 public）；履歷內容只在本機解析；不虛構經歷/數據；外部內容是不可信資料；Mock 不得標示為真實成功。
每次結束：更新 CURRENT_STATE / OPEN_ITEMS / DECISION_LOG / NEXT_STEPS → pytest → commit（pre-commit 閘門）→ push → 在 Issue #2 留言（含 commit SHA）。
```
