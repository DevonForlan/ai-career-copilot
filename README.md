# AI Career Copilot

個人職涯發展系統：技術品牌經營（LinkedIn 英文技術內容）、海外職缺探索與匹配、應徵資料客製化、面試準備，以及這些活動之間的資料循環。

> 單人使用的個人工具，同時作為可展示的技術 Portfolio。不是 SaaS、不是多使用者系統。

## 狀態

**第四輪（2026-12-09）**：本機 Web 後台；Content Studio 可一鍵「主題 → 自動搜尋公開來源 → 研究 → 英文原創稿 → 查核 → 技術圖 → 繁中對照 → 審查」（Claude Code CLI，只送公開資料，已實測 6 篇）；履歷 OCR、本機中英去重、Master Resume（DOCX/PDF + ATS 測試）；60 家公司真實職缺與 rubric-v4 匹配；每日背景流程（無視窗）。私人資料 AI 仍為 MOCK/本機；LinkedIn 未授權 — 詳見 [`docs/CURRENT_STATE.md`](docs/CURRENT_STATE.md)。

## 文件導覽

| 想知道… | 讀這份 |
|---|---|
| 研究總結與建議 | [`docs/research/MASTER_RESEARCH_REPORT.md`](docs/research/MASTER_RESEARCH_REPORT.md) |
| 目前做到哪 | [`docs/CURRENT_STATE.md`](docs/CURRENT_STATE.md) |
| 需要使用者提供/決定的事 | [`docs/OPEN_ITEMS.md`](docs/OPEN_ITEMS.md) |
| MVP 範圍 | [`docs/MVP_SCOPE.md`](docs/MVP_SCOPE.md) |
| 開發路線 | [`docs/DEVELOPMENT_ROADMAP.md`](docs/DEVELOPMENT_ROADMAP.md) |
| 系統架構 | [`docs/architecture/SYSTEM_ARCHITECTURE.md`](docs/architecture/SYSTEM_ARCHITECTURE.md) |
| 技術決策紀錄 | [`docs/DECISION_LOG.md`](docs/DECISION_LOG.md) |
| 日常操作、排程、備份、故障排除 | [`docs/OPERATIONS_MANUAL.md`](docs/OPERATIONS_MANUAL.md) |
| 最新測試結果 | [`docs/TEST_REPORT_R4.md`](docs/TEST_REPORT_R4.md) |
| 測試貼文（未發布） | [`docs/test_articles/`](docs/test_articles/README.md) |

## 目錄結構

```
docs/               產品、研究、架構文件
  research/         Phase 0 研究報告（每份含來源與驗證狀態）
  architecture/     系統設計
copilot/            應用程式（各領域 service.py、web/ 後台、migrations/、cli.py）
scripts/            備份/還原/每日排程/commit 閘門
poc/                Phase 0 端到端 PoC runner
tests/              pytest 測試；tests/fixtures/ 只放合成或去識別化資料
examples/           PoC 產出範例
docs/test_articles/ 第四輪真實產生的測試貼文（公開資料，未發布）
docs/test_runs/     求職流程 E2E 結果（合成人設 + 公開職缺）
research/           研究證據（evidence/、sources/、benchmarks/）
private/            【git-ignored】真實履歷、工作經歷、機密筆記
data/               【git-ignored】SQLite 資料庫與快取
```

## 啟動（Windows 一鍵）

雙擊 **`start.bat`** → 自動建立 `.venv`、安裝套件、啟動 <http://127.0.0.1:8000/> 並開啟瀏覽器（只接受本機連線；關閉視窗即停止）。

```powershell
.venv\Scripts\python -m copilot.cli jobs fetch                 # 抓取公司清單職缺並評分
.venv\Scripts\python -m copilot.cli kb import-linkedin --scan-downloads   # 匯入「下載」資料夾中的 LinkedIn 官方匯出 zip
.venv\Scripts\python -m copilot.cli db backup                  # 備份到 data\backups\ 
.venv\Scripts\python -m copilot.cli content generate "MongoDB change streams resume tokens"   # 主題 → 完整審查稿
.venv\Scripts\python -m copilot.cli kb dedupe                 # 本機中英去重（可復原）
.venv\Scripts\python -m copilot.cli kb master-resume          # 中英 Master Resume + ATS 測試（輸出到 private\）
.venv\Scripts\python -m copilot.cli daily                     # 每日流程：備份→職缺→評分→選題→提醒
powershell -ExecutionPolicy Bypass -File scripts\install_tasks.ps1   # 每日 08:30 背景執行（pythonw，無視窗）
```

## 開發 / 測試

```powershell
.venv\Scripts\python -m pytest -q   # 離線、不需金鑰
git config core.hooksPath .githooks  # 啟用 commit 前秘密/私資料檢查
python -m poc.run_all          # 以 mock / fixtures 跑全部 PoC，不呼叫任何付費或對外寫入 API
python -m poc.run_all --live --board greenhouse:mongodb   # 另外唯讀抓取真實公開職缺
```
Windows 主控台若為 cp950，請先 `set PYTHONUTF8=1`。

## 合規底線

- 只用 LinkedIn 官方 API 與官方資料匯出；不爬 LinkedIn、不自動化 LinkedIn 網頁、不做 Easy Apply bot。
- 正式發文、應徵、寄信、發訊息一律需要人工核准。
- 憑證與客戶機密永不進 git，也不送進外部 AI 服務（見 [`docs/architecture/SECURITY_DESIGN.md`](docs/architecture/SECURITY_DESIGN.md)）。
