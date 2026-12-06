# MVP Scope

## 1. MVP 一句話

**「每天自動找到值得投的海外職缺並說明理由；每週產出一篇有來源、經查核、我核准後才發布的英文技術文；並能快速產出只含真實經歷的客製化履歷。」**

## 2. 為什麼是這三件事

| 選擇 | 理由 |
|---|---|
| 職缺探索 + 可解釋匹配 | 價值最高、最可行：公開 ATS API 免金鑰、免授權，live PoC 已在 4 家公司 936 個真實職缺上跑通 |
| Content Studio（含查核） + 核准後發布 | 個人品牌主線；LinkedIn 自助 API 足以發文（文字/圖片/文件）；查核機制是與市面工具的主要差異 |
| 履歷客製化（DOCX） | 與職缺匹配共用同一份技能詞彙與 KB，邊際成本低；PoC 已完成 |

延後：Gmail/Calendar 自動化（需 Google OAuth 設定）、Premium 手動表單、人脈、面試、學習、AI 封面圖、雲端部署。

## 3. In scope（MVP = Phase 1–5 的 P0 部分）

1. **基礎**：SQLite schema、FastAPI + HTMX 骨架、Settings、EgressGate、keyring 秘密管理、每日備份、CLI + Task Scheduler 安裝腳本。
2. **知識庫**：KB CRUD（含 confidentiality / allowed_* / verification）、LinkedIn 官方匯出匯入（Profile、Positions、Skills、Education、Certifications）、denylist 管理。
3. **職缺**：Greenhouse/Lever/Ashby 抓取（使用者維護的公司清單）、去重、規則解析、四態簽證、rubric-v1 評分與報告、職缺列表/詳情頁、shortlist。
4. **內容**：手動選題、手動/RSS 加入來源、brief（引文驗證）、草稿（一個 LLM provider + mock）、review 全部檢查、程式化技術圖、核准。
5. **發布**：LinkedIn OIDC、文字 + 單張圖片貼文、outbox（冪等/backoff/對帳）、**click 模式**發布、排程提醒、token 到期提醒。
6. **履歷**：依 JD 產生 tailored DOCX + 真實性報告；求職追蹤（手動狀態）。

## 4. Out of scope（MVP 不做，但架構已預留）

自動排程發文（合規待決）、文章成效 API（不可得）、Gmail/Calendar、Cover letter 生成、PDF（若 Phase 5 無簡單可靠方案，先 DOCX→使用者以 Word 另存 PDF）、公司研究、市場統計頁、Premium/InMail、人脈、面試、學習、AI 圖片、雲端、雙語介面。

## 5. MVP 完成定義

- 連續 2 週每天自動抓取 ≥ 30 家目標公司職缺，Dashboard 顯示新職缺與分數，抽查 20 筆的簽證判定與證據 100% 正確（不得把 NOT_SPECIFIED 判成 AVAILABLE）。
- 至少 2 篇文章走完整流程並由使用者實際核准發布（**真實 API 發布需使用者本人授權，Phase 0 尚未進行**）。
- 至少 3 份 tailored 履歷產出，真實性報告中每條 bullet 都對應 KB 紀錄。
- `pytest` 全綠、CI（windows-latest）全綠、`pip-audit` 無高風險。
- 機密測試集（含客戶名、內網 IP、連線字串）100% 被 EgressGate 阻擋。

## 6. MVP 預估工作量（以單人、晚上/週末開發估）

| 區塊 | 估計 | 依據 |
|---|---|---|
| 基礎 + KB + 匯入 | 1.5 週 | schema 已完成 |
| 職缺 UI + 排程 + 公司清單 | 1 週 | 核心邏輯已完成 |
| Content Studio UI + LLM provider | 1.5 週 | brief/review 已完成 |
| LinkedIn 實際串接 | 0.5 週 | 需使用者建立 Developer App + Company Page |
| 履歷 + 追蹤 | 0.5 週 | tailor/DOCX 已完成 |
| 合計 | **約 5 週** | 為估計值，非承諾 |
