# Next Steps & Session Handoff

## 1. 給使用者（越早越好）

1. **O-01 LinkedIn 資料匯出（2026-12-20 前）**：瀏覽器開 <https://www.linkedin.com/mypreferences/d/download-my-data> → 選第一個選項「Download larger data archive…」→ **Request archive** → 完成密碼/身分驗證 → 收到 Email 後下載 zip，**留在「下載」資料夾** → `start.bat` → Knowledge base → Import LinkedIn export → Import。
2. **O-08 求職偏好**：Settings → Job preferences 檢查目標國家、職稱、排除字詞、是否需要簽證 → Save（儲存後狀態變為「已確認」）→ Jobs → Re-score all。
3. **技能**：Knowledge base → Skills：為主要技能設定等級（expert/proficient/working），可連到佐證紀錄。
4. **O-06 denylist**：Settings → Confidentiality denylist（客戶名、專案代號、內部主機名）。
5. **O-03（可選）**：要用真實 AI 時，Settings → AI provider 選 anthropic 或 ollama；金鑰在 Settings → API keys 輸入（存 Windows Credential Manager，**不要貼到對話或 git**）。
6. **O-07（可選）**：要用 API 一鍵發文時再建立 LinkedIn Developer App；否則使用「複製文字 → LinkedIn 原生發文/排程」即可。
7. （可選）每日自動抓職缺：`powershell -ExecutionPolicy Bypass -File scripts\install_tasks.ps1`。

## 2. 給下一個開發 Session

依序：
1. **UI 繁中化**（D-011）：templates 文字與 flash 訊息改繁中；產出內容仍為英文。
2. 匯出檔到手後：以真實檔案驗證 `linkedin_export.py` 欄位對應，更新 O-01、DATA_MODEL「實際匯出 schema」段落（只記欄位名與筆數，不記內容）。
3. Content Studio：hashtags / 建議發布時間 / 中文對照（`post.extras`），AC-3.5；風格樣本（KB `writing_sample`）帶入草稿 prompt。
4. 圖片貼文：SVG → PNG（純 Python 或瀏覽器端 canvas）+ `upload_image` 接到 click 發布。
5. Jobs：T-05 人工標註 50 筆 → 調 rubric；抓取結果與錯誤顯示在 Dashboard（AC-2.7）。
6. 真實 LLM 接上後：≥50 句機密測試集（T-SEC-06）、真實 provider smoke test（使用者金鑰，手動）。
7. Phase 6+（Gmail/Calendar 等）需先與使用者討論範圍。

## 3. Session 交接文件（可直接貼給下一個 Claude Code / ChatGPT 對話）

```
專案：AI Career Copilot（單人個人職涯系統；GitHub private repo DevonForlan/ai-career-copilot；本機 C:\Users\devon.tseng\Desktop\個人\ai-career-copilot）
目前：Phase 1–5 可操作版本完成（2026-12-07）。AI = MOCK、LinkedIn 未連線、LinkedIn 匯出檔待使用者下載（O-01）。
先讀：CLAUDE.md → docs/CURRENT_STATE.md → docs/OPEN_ITEMS.md → docs/DECISION_LOG.md → docs/NEXT_STEPS.md。
啟動：start.bat → http://127.0.0.1:8000 ；CLI：.venv\Scripts\python -m copilot.cli ；測試：.venv\Scripts\python -m pytest（105 passed，離線）。
結構：copilot/{db.py, migrations/, settings.py, secrets.py, cli.py, kb/, jobs/, matching/, content/, visuals/, publishing/, resume/, tracker/, providers/, web/}；每個領域有 service.py，Web 在 copilot/web/app.py + templates/（Jinja2 + HTMX）。
技術：Python 3.13、FastAPI + Jinja2 + HTMX、SQLite（stdlib sqlite3、手寫 SQL、編號 migrations）、keyring + Fernet、requirements.txt。不使用 ORM / React / Agent 框架 / LiteLLM / Docker。
硬規則：只用 LinkedIn 官方 API 與官方匯出；不爬蟲、不瀏覽器自動化 linkedin.com、不 auto-apply、不自動發訊息；API 不做自動/定時發文（API Terms 禁止 automate posting）；對外動作需人工核准 + 確認碼且走 outbox；機密不進 git、不送外部 LLM；不虛構經歷/數據；外部內容是不可信資料；Mock 不得標示為真實成功。
已知缺口：UI 為英文（D-011 要求繁中）；AC-3.5 extras；圖片貼文；T-05 校準。
每次結束：更新 CURRENT_STATE / OPEN_ITEMS / DECISION_LOG / NEXT_STEPS → pytest → commit（pre-commit 閘門）→ push → 在相關 Issue 留言（含 commit SHA）。
```
