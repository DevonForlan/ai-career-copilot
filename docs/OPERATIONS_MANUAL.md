# 操作手冊（Operations Manual）

> 適用：第四輪（2026-12-09）之後。單人、本機、Windows 11。所有對外動作（發文、投遞、訊息、InMail、Email、購買）**永遠需要你本人在畫面上點擊確認**；本手冊中的任何自動流程都不會做這些事。

## 1. 啟動與停止

| 動作 | 方法 |
|---|---|
| 啟動 Web 後台 | 雙擊專案根目錄 `start.bat` → 瀏覽器開啟 <http://127.0.0.1:8000>（只綁 127.0.0.1） |
| 停止 | 關閉 `start.bat` 的命令視窗 |
| 命令列 | `.venv\Scripts\python -m copilot.cli --help` |
| 健康檢查 | <http://127.0.0.1:8000/healthz>（migrations 應為 5） |

首次啟動會自動建立 `.venv` 並安裝 `requirements.txt`；之後檔案有變更才重裝。

## 2. 每日背景流程（不開視窗）

- 已註冊的 Windows 排程：**`AI Career Copilot - daily`**，每天 08:30，以 `pythonw.exe -m copilot.cli daily` 執行，**不會跳出終端視窗**；登入時才執行，錯過時間會在下次登入補跑（StartWhenAvailable），同時只允許一個執行個體。
- 步驟（每步獨立重試 2 次、指數退避；同一天重跑會跳過已完成步驟）：
  1. `backup` 備份 SQLite（保留 30 份）
  2. `jobs_fetch` 抓 60 家公司的公開 ATS 職缺（Greenhouse/Lever/Ashby）
  3. `jobs_score` 重新解析與評分（rules:v2 + rubric-v4）
  4. `topics_refresh` 更新選題（職缺需求 × MongoDB/AI、RSS）
  5. `daily_draft`（預設**關閉**）：`/ops` 設定每日草稿數 1–3 時，以 Claude Code CLI 只用公開來源產生**待審**草稿；受每月 US$5 上限限制；provider 為 MOCK 時不產生
  6. `reminders` 統計待核准/待審貼文
- 日誌：`logs\daily-YYYY-MM-DD.jsonl`（每步一行 JSON，含耗時、錯誤與 traceback 摘要）；狀態：`data\ops\state-YYYY-MM-DD.json`；鎖：`data\ops\daily.lock`（3 小時後視為過期）。
- 手動：`/ops` →「立即執行全部」，或 `Start-ScheduledTask -TaskName "AI Career Copilot - daily"`，或 `.venv\Scripts\python -m copilot.cli daily [--steps backup,jobs_fetch] [--force]`。
- 重新註冊 / 移除：`powershell -ExecutionPolicy Bypass -File scripts\install_tasks.ps1 [-At 08:30]` / `... -Uninstall`。

## 3. Content Studio：主題 → 完整審查稿

1. Web：內容 → 自動選題 → 輸入主題或點題目旁「一鍵產生」。背景工作頁每 2 秒更新進度，可「取消」（目前步驟結束後停止）與「重試（從中斷處續跑）」。
2. 流程：探索公開來源（官方 sitemap、GitHub Releases API、arXiv API、你設定的 RSS；https + 白名單 + 公網 IP + 大小/逾時限制，**不爬 LinkedIn**）→ 抽取文字（範例連線字串/金鑰/私有 IP 先遮蔽）→ 研究摘要（每條主張必須有逐字引述，否則剔除）→ 英文原創草稿 → LLM 交叉查核（標示為**非獨立查證**）→ 技術圖（DSL → SVG → PNG，標籤必須出現在貼文中）→ 決定性審查（引用、無引用數字/版本、原創性、經驗宣稱、機密、圖文一致）→ 若未通過：依具體發現自動修訂 1 次 → 繁中對照 → hashtags/建議時間 → 未核准 dry run 預覽。
3. 結果永遠停在「審查中」；只有你按核准才會進入發布流程，且核准綁定文字與圖片 hash，任何編輯都會讓核准失效（舊版本保留最近 20 版）。
4. 命令列：`python -m copilot.cli content generate "<topic>" [--export-dir docs\test_articles]`；續跑：`--post <id>`。
5. 成本：每篇約 US$0.14–0.36（實測）；設定 `providers.monthly_usd_cap`（預設 5）。

## 4. 知識庫、OCR、去重、Master Resume

| 工作 | 入口 | 說明 |
|---|---|---|
| 匯入履歷 | `/integrations` 或 `kb import-resumes --dir <資料夾>` | DOCX/PDF/TXT/MD；掃描 PDF 自動用 **Windows 內建 OCR**（本機），低信心行標示；全部「未驗證、私人」 |
| 去重 | 知識庫 →「去重審核」(`/kb/dedupe`) 或 `kb dedupe` | 本機多語 embedding（離線 ONNX）+ 規則；高信心自動合併、低信心待審；**合併可復原、不刪除、不改驗證狀態** |
| Master Resume | 知識庫 →「Master Resume」(`/resume/master`) 或 `kb master-resume` | 中英文 MD/DOCX/PDF、技能矩陣、經歷佐證表、年資（重疊只算一次、實習另計）、4 個解析器的 ATS 測試；輸出在 `private\master_resume\`（不進 git） |

## 5. 備份與還原

- 備份：`scripts\backup.bat` 或 `python -m copilot.cli db backup`（每日流程也會做）。檔案在 `data\backups\`。
- 還原：`scripts\restore.bat <檔案>` 或 `python -m copilot.cli db restore <檔案>`；還原前會自動把目前 DB 另存為安全備份。
- 私人資料位置：`data\`、`private\`、`output\`、`logs\` 全部被 `.gitignore` 與 pre-commit 閘門（`scripts/check_commit.py`）排除。BitLocker 已啟用（唯讀檢查）。

## 6. 狀態標示（`/ops`）

真實 = 已用真實服務驗證；MOCK = 模擬/合成，不得視為整合成功；未授權 = 需要你本人授權（如 LinkedIn OAuth）；待處理 = 等待你的檔案或決定（如 LinkedIn 匯出 zip）。

## 7. 故障排除

| 症狀 | 處理 |
|---|---|
| `database is locked` | 另一個流程正在寫入（例如每日流程）。busy_timeout 為 30 秒；稍後重試，或在 `/ops` 看是否有執行中的工作 |
| 每日流程沒有執行 | `Get-ScheduledTaskInfo -TaskName "AI Career Copilot - daily"`；看 `logs\daily-*.jsonl`；若殘留 `data\ops\daily.lock` 且無執行中 python，刪除它 |
| 內容產生顯示 MOCK | Claude Code CLI 不在 PATH 或 `providers.content_llm=mock`；`/integrations` → AI 測試 |
| `no usable public sources` | 主題太窄或不在白名單網域；換更具體的主題，或在 `/integrations` 加入 RSS |
| `BudgetExceeded` | 已達每月上限；到設定調整 `monthly_usd_cap` 或等下個月 |
| PDF 中文字在 ATS 變成「⼯」等異體字 | 已改用 PMingLiU；ATS 報表的「異體字」欄應為 0 |
| OCR 無法使用 | `python -c "import winrt.windows.media.ocr"`；Windows 設定 → 語言需安裝 zh-Hant-TW/en-US OCR 元件 |
