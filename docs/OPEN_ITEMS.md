# Open Items

需要使用者本人提供、決定或授權的事項，以及待驗證的技術問題。完成後移到最下方「已關閉」並註明日期。

## A. 需要使用者行動（依急迫性排序）

| ID | 事項 | 為什麼 | 期限 / 阻擋 |
|---|---|---|---|
| **O-01** | **下載 LinkedIn 完整資料匯出**：<https://www.linkedin.com/mypreferences/d/download-my-data> → 「Download larger data archive」→ Request archive → 驗證 → Email 連結下載 → zip 留在「下載」資料夾 → Web：Knowledge base → Import。**狀態：PENDING（2026-12-07 尚未在 Downloads 找到匯出檔）**；匯入器已完成並以合成 zip 測試，真實檔案驗證後才關閉。 | 2026-12-20 起 Connections 匯出不含 email、公司、職稱（官方說明 a1339364，**VERIFIED**）；使用者回報目前未受影響——以實際匯出欄位為準（匯入報告會列出欄位與填寫筆數）。KB 匯入也需要 | **2026-12-20 前** |
| O-02 | 確認目前 LinkedIn 訂閱方案（Me → Settings & Privacy → Subscriptions & payments，或 My Premium 頁面） | 不可假設為 Premium Career；決定 InMail 額度等設定 | Phase 7（不急，但越早越好） |
| O-03 | 選擇 LLM 成本方案（A/B/C）與預設模型（D-020）；提供對應 API key（存 Credential Manager，**不要貼到對話或 git**） | Phase 1 接上真實 provider | 阻擋 Phase 1 真實 LLM 測試 |
| O-05 | 提供真實履歷/工作經歷（放 `private/`，Phase 1 匯入後逐條標記 verification / confidentiality / allowed_*） | 匹配、履歷客製化、內容素材都需要 | 阻擋 Phase 1 驗收 |
| O-06 | 提供 denylist：客戶名稱、專案代號、內部主機名/網域（`private/denylist.txt`） | EgressGate 與機密審查 | 阻擋 Phase 1 驗收 |
| O-07 | 建立 LinkedIn Developer App（需關聯一個 LinkedIn Company Page）→ 加入「Sign In with LinkedIn using OpenID Connect」與「Share on LinkedIn」→ 設定 redirect URL → 本人完成 OAuth 授權 | 選配：只有要用 API 一鍵發文才需要；手動/原生排程不需要 | 阻擋 AC-4.6 真實測試（不阻擋其他功能） |
| O-08 | 確認求職偏好：目標國家/城市、職稱優先順序、薪資下限、是否接受 relocation、是否需要簽證擔保、遠端可接受時區 | 匹配設定 | Phase 2 |
| O-09 | 檢視並增刪 `examples/companies.example.yaml`（60 家，49 已驗證） | 職缺來源清單 | Phase 2 |
| O-10 | 提供 3–5 篇自己寫過的文章/貼文（英文或中文皆可）作為風格樣本 | 寫作風格 profile | Phase 3 |
| O-11 | 確認是否啟用 BitLocker | 靜態資料加密基線 | Phase 1 |
| O-12 | （若要 Gmail 整合）決定 Google OAuth 使用 Personal mode 或 Testing mode（Personal 為一次性選擇；Testing 7 天過期） | Phase 6 | 非 MVP |
| O-14 | 在 Settings 確認求職偏好與「需要簽證」設定後按 Save；在 KB 設定技能等級 | 目前用預設值（標示未確認）評分 | Phase 2 驗收 |
| O-15 | 啟用 GitHub Actions CI：執行 `gh auth refresh -s workflow`（GitHub 拒絕沒有 workflow 權限的 token 建立 workflow 檔），之後把 `scripts/ci-workflow.yml` 移到 `.github/workflows/ci.yml` | 自動測試 + pip-audit + 私資料檢查 | 不阻擋功能 |
| O-13 | 人工審閱研究文件中的價格與條款解讀（公司政策：AI 產出須人工審閱） | 合規 | 使用前 |

## B. 待技術驗證（不需使用者決定，但需真實環境）

| ID | 問題 | 驗證方式 | Phase |
|---|---|---|---|
| T-01 | `urn:li:person:{sub}` 是否可作為 Posts API author | 首次真實發文 | 4 |
| T-02 | `http://localhost` redirect 是否被 LinkedIn 接受 | 建立 App 時測試；不行則用官方 token generator | 4 |
| T-03 | `GET /rest/posts/{urn}` 僅 `w_member_social` 是否可讀（可改善對帳） | 真實呼叫 | 4 |
| T-04 | 真實每日限額（Developer Portal Analytics） | 觀察 | 4 |
| T-05 | 規則式 JD 解析在 50 筆真實職缺的 precision/recall | 人工標註 | 2 |
| T-06 | 原創性門檻校準 | 10 組人工判定 | 3 |
| T-07 | RenderCV PDF 的 ATS 可解析性（關閉 icons 後） | 2 種開源解析器 | 5 |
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
