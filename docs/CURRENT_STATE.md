# Current State

> 最後更新：2026-12-07｜階段：**Phase 1–5 可操作版本（MVP 骨幹完成，等待使用者真實資料）**｜追蹤：GitHub Issue #2

## 一句話

本機 Web 管理後台已可實際操作（`start.bat` 一鍵啟動，僅 127.0.0.1）：個人知識庫 + LinkedIn 官方匯出匯入器、48 家公司職缺抓取與 rubric-v2 匹配（實測 8,492 筆真實職缺）、Content Studio（來源→brief→草稿→審查→人工核准→技術圖）、發布（手動/原生排程輔助、dry run、需 token 的 click 發布）、履歷生成（DOCX/MD，真實性報告）、求職追蹤。**AI 目前為 MOCK（無金鑰）；LinkedIn 未連線；LinkedIn 匯出檔尚未取得（O-01）。**

## 啟動方式

1. 雙擊專案根目錄 `start.bat`（首次會自動建立 `.venv` 並安裝套件，約 1–3 分鐘）。
2. 瀏覽器自動開啟 <http://127.0.0.1:8000/>；關閉命令視窗即停止。
3. 其他指令（命令列）：`.venv\Scripts\python -m copilot.cli --help`；每日排程：`powershell -ExecutionPolicy Bypass -File scripts\install_tasks.ps1`（使用者自行執行）。

## 完成度（Phase 1–5）

| Phase | 狀態 | 已完成 | 未完成 / 阻擋 |
|---|---|---|---|
| 1 Foundation & KB | ✅ 可用 | migrations（`copilot/migrations/`）、備份/還原/保留 30 份、Settings、keyring 秘密、Fernet token、KB CRUD + 技能、LinkedIn 匯出匯入器（idempotent、欄位檢查報告、敏感欄位與第三方 PII 不匯入）、CLI、`start.bat`、pre-commit 秘密/私資料閘門、CI 設定檔（尚未啟用：`scripts/ci-workflow.yml`，見 O-15） | 真實匯出檔驗證（O-01）；UI 文字為英文（D-011 要求繁中 → 見已知問題） |
| 2 Jobs & Matching | ✅ 可用 | 公開 ATS 抓取（關閉/重開消失職缺、背景抓取）、規則解析 + 四態簽證、rubric-v2（地點/職稱硬篩、非技術職降分）、職缺列表/篩選/triage/詳細解釋、手動加入職缺 | 偏好未經使用者確認（O-08）；技能尚未輸入故分數偏低；T-05 人工標註校準 |
| 3 Content Studio | ✅ 可用（MOCK AI） | 來源（URL 擷取 / 貼上）、brief（引用逐字驗證）、草稿、審查（引用、未引用數字、第一人稱經歷、機密、原創性、圖文一致）、人工核准（綁 hash）、技術圖 DSL + 即時 SVG 預覽/下載 | 真實 LLM（O-03）；hashtags/建議時間/中文翻譯（AC-3.5） |
| 4 Publishing | ◐ 骨架 + Mock | 預設手動/LinkedIn 原生排程輔助、dry run（顯示將送出的請求，不送出）、OAuth（state 驗證、單次使用）、click 發布（需 token + 核准 + 確認碼）、outbox/對帳 UI、token 到期提醒 | 真實 OAuth 與發文（O-07, AC-4.6）；圖片貼文 UI |
| 5 Application | ✅ 可用 | KB → tailor → DOCX/MD（PDF 選配：pandoc+typst）、真實性報告、版本紀錄、求職追蹤（狀態、時間軸、跟進日、貼上 Email 規則分類 → 提議 → 一鍵套用、不倒退） | 真實經歷資料（O-05）；PDF ATS 驗證（T-07） |

## 真實 vs Mock

| 整合 | 狀態 |
|---|---|
| Greenhouse / Lever / Ashby 公開 API | **真實**：2026-12-07 48/48 公司 HTTP 200，8,492 筆職缺抓取並評分（2 分 51 秒） |
| LLM | **MOCK**（擷取式 brief + 模板草稿，UI 明示 MOCK）；Anthropic / Ollama adapter 已接線但未以真實金鑰呼叫 |
| LinkedIn 發文 | **未連線**；dry run 與 MockTransport 測試；從未呼叫 LinkedIn API |
| LinkedIn 資料匯出 | **尚未取得**；匯入器以合成 zip（真實欄位名稱）測試 |

## 最新測試結果（2026-12-07）

- `python -m pytest` → **105 passed**（離線、不需金鑰；含 Web 路由、安全閘門、端到端流程）
- 實際啟動伺服器：`/healthz` → `{"ok":true,"migrations":2}`；主要頁面 200；外部 Host 標頭 → 403
- pre-commit：含 `sk-ant-…` 的檔案 commit 被阻擋（實測）
- Live 職缺：見上表；預設偏好下 2,114 筆通過篩選，主要剔除原因：地點 4,589、職稱排除 1,784、明確不擔保簽證 5

## 已知問題

- **UI 語言**：D-011 決定介面只做繁中，但本輪 UI 為英文。下一步做繁中化（不影響功能）。
- rubric-v2 依 live 結果調整過兩次（見 D-021），仍未經人工標註校準（T-05）。
- 使用者技能為空時所有技能維度為 0 → 分數普遍偏低，屬預期；匯入 LinkedIn 並在 KB 設定技能等級後重新評分。
- LinkedIn Skills 匯入時等級未知 → 預設 `working` + `unverified`，需使用者調整。
- 抓取在 Web 為背景執行緒；伺服器關閉時中斷（下次重抓即可，idempotent）。
- PDF 需另外安裝 pandoc + typst；未安裝時僅產出 DOCX/MD。

## 下一步

見 [`NEXT_STEPS.md`](NEXT_STEPS.md)。阻擋項見 [`OPEN_ITEMS.md`](OPEN_ITEMS.md)（最急：O-01 LinkedIn 資料匯出，2026-12-20 前）。
