# Open Items

需要使用者本人提供、決定或授權的事項，以及待驗證的技術問題。完成後移到最下方「已關閉」並註明日期。

## A0. 第四輪（2026-12-09，Issue #2 comment 7538519559）逐項狀態

| 項目 | 狀態 | 證據 |
|---|---|---|
| Claude Code CLI 真實文章生成 E2E | **DONE** | `claude_cli`（claude-sonnet-5-5）真實產生 6 篇；每步耗時/成本記錄在 `docs/test_articles/*/checks.json`；合計 US$1.16 |
| 自動多來源搜尋 | **DONE** | `content/discovery.py`：官方 sitemap + GitHub Releases + arXiv + RSS；去重、日期/版本、權威分數、組織獨立性；SSRF 防護與測試 |
| ≥5 篇 MongoDB × AI 英文測試貼文＋配圖 | **DONE** | 6 篇（`docs/test_articles/`），全部有 PNG 技術圖、alt text、繁中對照、hashtags、來源與逐字引述；5 篇通過所有自動門檻，1 篇（#4）仍未通過（保留為失敗案例） |
| 來源獨立性 | **PARTIAL** | 3/6 篇有 2 個獨立組織（MongoDB + arXiv）；#2/#4/#5 只有 MongoDB 官方來源，已標 ⚠️ |
| 技術正確性/引用/原創性查證 | **DONE（自動）/ 需人工** | quote 逐字比對、引用解析、quality.py 9 面向；LLM 交叉查核標示非獨立；人工審閱仍必要 |
| T-06 原創性門檻 | **DONE（合成資料）** | 16 組標註對；holdout 52/54；`docs/research/ARTICLE_QUALITY_EVAL.md`；建議再用 ~10 篇真實草稿人工判定 |
| 一鍵主題 → 完整審查稿（UI） | **DONE** | `/content/ideas` 一鍵產生、`/tasks/{id}` 進度/取消/重試；版本保留 20 版；編輯使核准失效（測試） |
| 生成式圖片 adapter | **BLOCKED（不購買）** | 維持可驗證的技術圖（DSL→SVG→PNG）；未購買任何服務 |
| 履歷去重 | **DONE（待你審核 13 組）** | 本機多語 embedding + 規則；39 組 → 自動合併 26（可復原）、待審 13：`/kb/dedupe` |
| 掃描 PDF OCR | **DONE** | Windows 內建 OCR（本機）：2 頁、33 行、0 行低信心；合成樣本準確率 0.97–1.0 |
| Master Resume（中英、技能矩陣、佐證表、年資） | **DONE（草稿，全部未驗證）** | `private/master_resume/`；全職 6.0 年 / 實習 1.3 年（直接相加 12.4，重疊 77 個月只算一次）；16 技能中 12 個有紀錄佐證 |
| DOCX/PDF + ATS（T-07） | **DONE** | 中英 × 4 解析器全部通過；修正 PDF 康熙部首與連字問題 |
| JD 標註 ≥50 + precision/recall | **DONE（AI 輔助標註）** | 63 筆（dev 41 / test 22）、rules:v2；`docs/research/JD_ANNOTATION_REPORT.md`；**不是你的偏好標註** |
| 匹配校準 | **PARTIAL** | rules:v2 + rubric-v4（EMEA 修正）；你的「適合/不適合」標註仍需 ≥50 筆（T-05） |
| 完整求職流程 ≥3 職缺 | **DONE（合成人設）** | `scripts/e2e_application.py` → `docs/test_runs/application_e2e/`：3 個真實公開職缺，追蹤→履歷→求職信（0 無依據句）→應徵包→面試題＋回饋；狀態停在「準備中」，**未投遞** |
| 面試教練改進 | **DONE** | STAR rules-v2（明確標籤、更多動詞）；E2E 發現並修正 |
| 每日排程與背景執行 | **DONE** | `copilot/ops/runner.py` + Task Scheduler（pythonw，無視窗）；實測 271 秒 exit 0 |
| 狀態標示（真實/Mock/未授權/待處理） | **DONE** | `/ops` |
| 操作手冊 | **DONE** | `docs/OPERATIONS_MANUAL.md` |
| 安全回歸 | **DONE** | SSRF（含重新導向）、prompt injection、egress、CSRF/Host、zip bomb、commit 閘門、核准 hash、冪等：`tests/test_security_r4.py` 等 |
| LinkedIn 匯出 zip 再檢查 | **BLOCKED（本人）** | 下載資料夾與 `private/` 2026-12-09 仍無 |
| Gmail / Calendar | **PARTIAL（維持 mock/.ics）** | 依 Issue 要求不做真實整合 |
| Premium/InMail 策略 | **PARTIAL** | 帳本與方案矩陣不變；未取得你的方案資訊，不編造數據 |

## A. 待辦狀態（2026-12-07 第三輪：CC 盡可能代為處理；只剩本人才能做的步驟）

狀態：**DONE** 已完成並有實證｜**PARTIAL** 系統端完成、剩本人步驟或資料｜**BLOCKED** 只有本人能解除。

| ID | 事項 | 狀態 | 實證 / 已代為完成 | 剩下只有本人能做的 |
|---|---|---|---|---|
| **O-01** | LinkedIn 完整資料匯出 | **BLOCKED（本人申請）** | 匯入器完成（合成 zip 測試）；2026-12-07 再次掃描 Downloads 與 `private/linkedin_export/`：無匯出檔；已在瀏覽器開啟官方頁面 | 在官方頁按 Request archive、完成驗證、從 Email 下載（**12/20 前**）。下載後放「下載」資料夾即可，其餘由系統/CC 處理 |
| O-02 | LinkedIn Premium 方案 | **PARTIAL** | 方案能力矩陣與 InMail 額度/累積上限（LinkedIn Help）、手動 InMail 帳本、月配額（不超過上限）、手動洞察紀錄：`/premium`；無任何方案證據 → 維持「未確認」 | 到 <https://www.linkedin.com/mypreferences/d/premium-manage-account> 看方案名稱，在 `/premium` 選擇 |
| O-03 | LLM provider | **PARTIAL** | 研究 `research/CLAUDE_CODE_HEADLESS_RESEARCH.md`；新增 `claude_cli` provider（headless、無工具、單次/每月上限、移除 API key 環境變數防誤計費、**只送公開資料**）；2026-12-07 真實測試：公開合成句 1 次，7.3 秒、US$0.000126；個資等級請求被 EgressGate 擋下 | 決定是否切換（設定 → AI provider）；若用公司帳號登入的 Claude Code，依公司政策只送公開資料（已強制）；求職信潤飾建議裝 Ollama（本機） |
| O-05 | 既有履歷 | **PARTIAL** | 在使用者指定的「個人/履歷」資料夾找到 6 個本人履歷檔，**本機解析**匯入 KB：80 筆紀錄（經歷/成就/專案/學歷/筆記）+16 個技能建議，全部「未驗證、私人、不可用於履歷/LLM」；1 個 PDF 為掃描影像無法擷取。下載資料夾中**他人姓名**的履歷未讀取、未匯入。內容未送任何外部服務（含 Claude） | 逐筆檢查 KB 中「未驗證」紀錄：合併中英文重複（已標 `possible_duplicate_of`）、改為已驗證/自填、勾選可用於履歷 |
| O-06 | denylist | **PARTIAL** | 由「桌面/專案」子資料夾**名稱**產生 7 個候選詞（不開啟檔案內容），存 `private/`；待審期間匯入時已視為機密 | 在 `/integrations` 勾選接受/拒絕（約 1 分鐘） |
| O-07 | LinkedIn Developer App | **BLOCKED（本人帳號）** | 設定指南 `setup/LINKEDIN_DEVELOPER_APP.md`；redirect URI 檢查顯示在 `/integrations`；dry run 已含圖片上傳步驟 | 建立 App、關聯（自己的）公司頁、OAuth 同意。不做也可：手動/原生排程發文 |
| O-08 / O-14 | 求職偏好、技能 | **PARTIAL** | 依履歷建立暫定值：技能 16 個（`working`+`unverified`）、年資 5 年（由履歷日期聯集計算，標 `_tentative`）；`home_country=Taiwan`；偏好仍標「未確認」 | 薪資下限、簽證資格、可搬遷國家只能由你決定（Settings → 求職偏好 → Save） |
| O-09 | 公司清單 | **DONE** | live probe 新增 12 家（Greenhouse 名稱核對/Ashby 標題核對）→ 60 家目標公司全部抓取成功，9,114 筆開放職缺 | — |
| O-10 | 寫作樣本 | **BLOCKED（需本人確認）** | 以檔名搜尋桌面/文件/下載：沒有文章/貼文/部落格類檔案；只有黑客松 Devpost 專案文件（可能非本人文風或為 AI 協作產出，未讀取、未匯入） | 提供 3–5 篇你親自寫的貼文/文章，或確認 Devpost 文件可作樣本 → KB 類型「寫作樣本」 |
| O-11 | BitLocker | **DONE** | 唯讀檢查 C:：`BitLockerProtection=1`（已啟用）；`/integrations?bitlocker=1` 可重查；未修改任何設定 | — |
| O-12 | Gmail / Calendar | **PARTIAL** | 研究 `research/GOOGLE_GMAIL_CALENDAR_SCOPES.md`（建議 gmail.metadata/readonly、calendar.app.created，永不 send）；Calendar 以 `.ics` 匯出替代（不需授權、不發邀請）；Gmail mock 信箱走同一分類流程 | 若要真實 Gmail：建立 Google Cloud 專案 + OAuth 同意（本人） |
| O-13 | 人工審閱研究文件 | **BLOCKED（公司政策）** | 新增 3 份研究文件，UNVERIFIED 處已標示 | 使用前人工審閱（公司政策：AI 產出須人工審閱） |
| O-15 | GitHub Actions CI | **BLOCKED（本人瀏覽器核准）** | `gh auth status`：token scope 為 gist/read:org/repo，缺 workflow；本機 pytest 134 passed | 執行 `gh auth refresh -h github.com -s workflow` 並在瀏覽器核准；之後 CC 把 `scripts/ci-workflow.yml` 移到 `.github/workflows/` |

## B. 待技術驗證（不需使用者決定，但需真實環境）

| ID | 問題 | 驗證方式 | Phase |
|---|---|---|---|
| T-01 | `urn:li:person:{sub}` 是否可作為 Posts API author | 首次真實發文 | 4 |
| T-02 | `http://localhost` redirect 是否被 LinkedIn 接受 | 建立 App 時測試；不行則用官方 token generator | 4 |
| T-03 | `GET /rest/posts/{urn}` 僅 `w_member_social` 是否可讀（可改善對帳） | 真實呼叫 | 4 |
| T-04 | 真實每日限額（Developer Portal Analytics） | 觀察 | 4 |
| T-05 | 規則式 JD 解析與 rubric 校準 | 第四輪：63 筆 AI 輔助技術標註、rules:v2（test F1：required 0.807、any 0.920、min_years 0.846）；**你的偏好標註**仍需 ≥50 筆（`/insights`） | 2 |
| T-06 | 原創性門檻校準 | **DONE（合成）**：16 組、holdout 52/54；quality.py 接入審查；待補 ~10 篇真實草稿人工判定 | 3 |
| T-07 | Master Resume DOCX/PDF 的 ATS 可解析性 | **DONE**：4 種開源解析器 × 中英版全部通過（召回 ≥0.95、異體字 0） | 5 |
| T-08 | SQLCipher Windows wheel 是否含 FTS5（若改用 DB 加密） | 安裝測試 | 10 |
| T-09 | Python TLS（ind.nl 憑證錯誤）→ `truststore` | 已在 jobs/content 抓取注入 truststore；ind.nl 未測 | 7 |
| T-10 | LinkedIn 「see more」截斷長度 | 真實測試貼文 | 4 |
| T-11 | Gemini 免費層實際配額 | AI Studio | 1（若選 A） |
| T-12 | MongoDB 認證考試官方價格、其他證照價格（JS 渲染頁） | 瀏覽器 | 8 |

## C. 已知但暫不處理

- `mongodb-dba-trainer` 目前沒有匯出指令；若要匯入學習進度，需在該專案另行討論（其 CLAUDE.md 規定 V2 範圍需另議）。
- Workday 職缺不自動化。
- Reddit 不作為來源。

## 已關閉

| ID | 事項 | 關閉日期 | 結果 |
|---|---|---|---|
| — | GitHub repo 建立 | 2026-12-06 | `DevonForlan/ai-career-copilot`（private） |
| O-04 | 發布模式 | 2026-12-07 | 使用者於 Issue #2 確認維持 click 預設；API 不做定時發文；排程改用 LinkedIn 原生排程（D-010、D-023） |
| — | 2026-12-20 Connections 匯出欄位變更是否屬實 | 2026-12-07 | 官方說明頁 VERIFIED；但依使用者指示不視為阻擋，以實際匯出 schema 為準 |
