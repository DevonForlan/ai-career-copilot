# Current State

> 最後更新：2026-12-07（第三輪）｜階段：**Phase 1–5 完成 + Phase 6 擴充（繁中 UI、履歷匯入、選題、圖片貼文、求職信/應徵包、面試教練、洞察、Premium、整合狀態）**｜追蹤：GitHub Issue #2

## 一句話

本機 Web 後台（`start.bat`，僅 127.0.0.1，繁體中文介面）涵蓋：知識庫（已用本機解析匯入你的既有履歷，全部待審）、60 家公司 9,114 筆真實職缺與 rubric-v3 匹配、評分校準、職涯洞察與課程推薦、Content Studio（自動選題 → 研究 → 草稿 → 審查 → 核准 → 技術圖/圖片 → hashtags/建議時間/中文對照）、發布（手動/原生排程、dry run 含圖片、click 發布）、履歷/求職信/應徵包、英語面試練習、Premium/InMail 帳本、面試行程 .ics。**預設 AI 仍為 MOCK**（`claude_cli` 已實測可用，只送公開資料）；LinkedIn 未連線；LinkedIn 匯出檔尚未取得（O-01）。

## 啟動方式

1. 雙擊專案根目錄 `start.bat`（首次自動建立 `.venv` 並安裝套件；`requirements.txt` 變更時自動重裝）。
2. 瀏覽器自動開啟 <http://127.0.0.1:8000/>；關閉命令視窗即停止。
3. 命令列：`.venv\Scripts\python -m copilot.cli --help`
   - `kb import-resumes --dir <資料夾>`、`kb denylist-candidates --dir <專案資料夾>`、`kb import-linkedin --scan-downloads`
   - `jobs import-watchlist`、`jobs fetch`、`jobs score`；每日排程：`powershell -ExecutionPolicy Bypass -File scripts\install_tasks.ps1`（自行執行）

## 頁面

儀表板｜知識庫（含 LinkedIn 匯入）｜職缺（評分、篩選、標註、應徵包、面試練習）｜內容（自動選題、貼文工作流）｜應徵紀錄｜履歷｜洞察（技能需求/缺口、課程、校準）｜求職教練｜寄件匣｜Premium｜整合（集中狀態、履歷匯入、denylist 候選、.ics、Gmail mock、RSS、AI 測試）｜設定

## 完成度

| 範圍 | 狀態 | 說明 |
|---|---|---|
| Phase 1 Foundation & KB | ✅ | + 履歷匯入（DOCX/PDF/TXT/MD，本機）、denylist 候選審閱、migrations 003/004 |
| Phase 2 Jobs & Matching | ✅ | 60 家（+12 家 live 驗證）；rubric-v3（限定國家的遠端需當地工作權）；標註 + AUC/門檻校準報告；效能索引 |
| Phase 3 Content | ✅（AI = MOCK 預設） | 自動選題（職缺需求 × MongoDB/AI、RSS）、hashtags、建議時間（經驗法則，標明非官方數據）、中文對照 |
| Phase 4 Publishing | ◐ | 圖片貼文（SVG→PNG、核准綁定 sha256、dry run 三步驟、MockTransport 測試）；真實 OAuth/發文仍待 O-07 |
| Phase 5 Application | ✅ | + 求職信（只引用可用紀錄、列缺口、偵測無依據數字/技能）、應徵包 zip（履歷+求職信+檢查清單） |
| Phase 6+ 擴充 | ✅/◐ | 英語面試（規則式回饋）、課程推薦（官方免費資源）、職涯洞察、Premium/InMail 帳本、.ics 行程、Gmail mock、整合狀態頁、`claude_cli` provider + 成本上限 |

## 真實 vs Mock

| 整合 | 狀態 |
|---|---|
| Greenhouse / Lever / Ashby 公開 API | **真實**：2026-12-07 60/60 公司成功，9,114 筆開放職缺（5 分 54 秒） |
| RSS（MongoDB blog、AWS Database blog） | **真實**：18 個題目（8 需求 + 10 RSS） |
| LLM | 預設 **MOCK**。`claude_cli` **真實測試 1 次**（公開合成句，US$0.000126）；Anthropic API / Ollama adapter 未以真實金鑰/模型呼叫 |
| LinkedIn 發文 / 圖片上傳 | **未連線**；dry run + MockTransport；從未呼叫 LinkedIn API |
| LinkedIn 資料匯出 | **尚未取得**（Downloads 與 private/ 皆無） |
| 既有履歷 | **真實**：6 檔中 5 檔解析、80 筆紀錄（全部未驗證）；1 檔為掃描影像 |
| Gmail | **Mock**（合成信件）；Calendar 以 .ics 替代（真實可用） |
| BitLocker | 唯讀檢查：C: 已啟用 |

## 最新測試結果（2026-12-07）

- `python -m pytest` → **134 passed**（離線、不需金鑰）
- 實際伺服器 smoke：15 個頁面 200（`/jobs` 0.4 s，加索引前 28 s）；外部 Host 403；跨站 POST 403；`/healthz` → migrations 4
- Live 職缺：rubric-v3 後 2,149 筆通過硬篩、464 筆 ≥ 60 分
- 課程連結：34 個中 32 個 HTTP 200（dev.mysql.com、quickstarts.snowflake.com 對腳本回 403，瀏覽器正常）

## 已知問題

- 匯入的履歷紀錄有中英文重複（已標 `possible_duplicate_of`），需人工合併；`_split_header` 對職稱/公司的切分是啟發式。
- 技能等級預設 `working + unverified`；年資 5 年為暫定值。
- 建議發布時間為經驗法則，累積 10 篇以上成效後才改用自己的數據。
- 中文對照在 MOCK 下只是標示 MOCK 的預留文字；需真實 LLM（公開資料可用 `claude_cli`）。
- rubric-v3 仍未經 ≥50 筆人工標註校準（T-05）。
- 部分 JS 渲染的官方價格頁無法以腳本驗證（研究文件已標 UNVERIFIED）。

## 下一步

見 [`NEXT_STEPS.md`](NEXT_STEPS.md)；逐項狀態見 [`OPEN_ITEMS.md`](OPEN_ITEMS.md)。
