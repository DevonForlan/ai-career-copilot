# AI Career Copilot

個人職涯發展系統：技術品牌經營（LinkedIn 英文技術內容）、海外職缺探索與匹配、應徵資料客製化、面試準備，以及這些活動之間的資料循環。

> 單人使用的個人工具，同時作為可展示的技術 Portfolio。不是 SaaS、不是多使用者系統。

## 狀態

**Phase 0（研究、架構、PoC）完成，待審閱** — 詳見 [`docs/CURRENT_STATE.md`](docs/CURRENT_STATE.md)。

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

## 目錄結構

```
docs/               產品、研究、架構文件
  research/         Phase 0 研究報告（每份含來源與驗證狀態）
  architecture/     系統設計
copilot/            應用程式原始碼（Phase 0 PoC 核心，Phase 1 起擴充 UI/CLI）
poc/                Phase 0 端到端 PoC runner
tests/              pytest 測試；tests/fixtures/ 只放合成或去識別化資料
examples/           PoC 產出範例
research/           研究證據（evidence/、sources/、benchmarks/）
private/            【git-ignored】真實履歷、工作經歷、機密筆記
data/               【git-ignored】SQLite 資料庫與快取
```

## 快速開始（PoC）

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -q
python -m poc.run_all          # 以 mock / fixtures 跑全部 PoC，不呼叫任何付費或對外寫入 API
python -m poc.run_all --live --board greenhouse:mongodb   # 另外唯讀抓取真實公開職缺
```
Windows 主控台若為 cp950，請先 `set PYTHONUTF8=1`。

## 合規底線

- 只用 LinkedIn 官方 API 與官方資料匯出；不爬 LinkedIn、不自動化 LinkedIn 網頁、不做 Easy Apply bot。
- 正式發文、應徵、寄信、發訊息一律需要人工核准。
- 憑證與客戶機密永不進 git，也不送進外部 AI 服務（見 [`docs/architecture/SECURITY_DESIGN.md`](docs/architecture/SECURITY_DESIGN.md)）。
