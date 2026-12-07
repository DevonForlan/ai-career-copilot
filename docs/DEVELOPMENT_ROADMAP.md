# Development Roadmap

## 0. 與原始規劃的差異（重新排序理由）

原規劃：KB → Content → LinkedIn Publishing → Jobs → Application → Premium → Networking/Learning → Interview → Analytics → Hardening。
調整後：**KB → Jobs → Content → Publishing → Application → Gmail/Calendar → Premium/Networking/Company → Learning/Interview → Analytics → Hardening**。

| 調整 | 理由（證據） |
|---|---|
| Jobs 提前到 Phase 2 | 完全不依賴外部授權（公開 ATS API 免金鑰，live PoC 已驗證）；直接服務「海外求職」主目標；`job_fact` 產生的技能需求會成為 Content 選題的輸入 |
| Publishing 保持在 Content 之後，但範圍縮小 | 自助 API 只有發文能力、無 analytics、無 refresh token；需要使用者建立 Developer App（且須關聯 Company Page）→ 放在不阻塞其他工作的位置 |
| Gmail/Calendar 獨立成 Phase 6 | 需要 Google OAuth（Personal mode 設定、一次性決定）；分類器已可用 fixture 先開發 |
| Premium 與 Networking、Company Intelligence 合併 | 研究顯示 Premium 功能全部只能 MANUAL / ASSISTED / EQUIVALENT，本身工作量小，與 CRM 共用資料表 |

MVP = Phase 1–5 的 P0 項目（見 MVP_SCOPE）。

---

## Phase -1 — Project Initialization ✅
完成：本機目錄、Private repo `DevonForlan/ai-career-copilot`、main branch、README/CLAUDE.md/.gitignore/.env.example、Issue #1。

## Phase 0 — Research and Architecture ✅（本輪）
完成：19 份研究文件、8 份架構文件、10 份產品文件、PoC 程式碼與 38+ 測試、live 職缺探測。剩餘未驗證事項見 OPEN_ITEMS。

---

## Phase 1 — Foundation & Personal Knowledge Base（P0）✅ 2026-12-07（真實匯出檔驗證待 O-01）
- **Objective**：可在本機啟動的後台；真實個人資料安全地進入 KB。
- **Scope**：FastAPI + Jinja2 + HTMX 骨架；Settings；KB CRUD；LinkedIn 官方匯出匯入；denylist；keyring + Fernet；EgressGate 接上真實 provider（一個）；CLI（db init/backup）；pre-commit secret scan；CI（windows-latest）。
- **Dependencies**：Phase 0 schema。使用者提供：LinkedIn 資料匯出（**建議 2026-12-20 前下載**）、denylist 內容、LLM provider 選擇與 API key。
- **Technical Requirements**：Python 3.12+；`keyring`、`cryptography`、`fastapi`、`uvicorn`、`jinja2`。
- **Deliverables**：`copilot/web/`、`copilot/kb/`、`copilot/cli.py`、`start.bat`、`.pre-commit-config.yaml`、`.github/workflows/ci.yml`。
- **Acceptance Criteria**：AC-1.x（ACCEPTANCE_CRITERIA）。
- **Testing**：KB CRUD、匯入解析（以合成匯出檔）、CHECK 約束、egress 測試集、備份/還原。
- **Security**：private/ 與 DB 不進 git（CI 檢查）；token 加密；pre-commit 掃描。
- **External APIs**：LLM provider（一個）。
- **Risks**：LinkedIn 匯出格式變動（2026-12-20 起 Connections 欄位縮減）→ 匯入器容錯。
- **Completion Definition**：使用者能把真實經歷匯入並標記可見度；所有 AC-1 通過。

## Phase 2 — Job Discovery & Matching（P0）✅ 2026-12-07（T-05 校準待做）
- **Objective**：每日自動產生有證據的職缺排名。
- **Scope**：`config/companies.yaml`（從 `examples/companies.example.yaml` 起步）；3 種 ATS fetcher；排程；job list/detail UI；shortlist；LLM 輔助抽取（證據驗證）作為選配；人工標註 50 筆作為校準集。
- **Dependencies**：Phase 1（KB 技能 → `user_skill`）。
- **Deliverables**：`copilot/providers/jobsources.py`、`copilot cli jobs fetch/score`、Jobs UI、`tests/fixtures/jobs_*_sample.json` 回歸測試。
- **Acceptance**：AC-2.x。
- **Testing**：真實樣本 fixture 回歸、四態簽證標註集、precision@10。
- **Security**：JD 為不可信輸入；LLM 抽取用 `data_level="public"`。
- **External APIs**：Greenhouse/Lever/Ashby 公開 API。
- **Risks**：規則解析漏抓；公司更換 ATS → fetcher 回報 404 時提示更新 token。
- **Completion**：連續 7 天排程成功；抽查準確率達標。

## Phase 3 — Content Studio（P0）◐ 2026-12-07 可操作（MOCK AI；AC-3.5 extras 待做）
- **Objective**：從選題到可核准草稿 ≤ 90 分鐘。
- **Scope**：Topic/Source 管理、RSS 抓取（feedparser + 文字抽取）、brief、草稿、review、技術圖、Draft Review 頁、寫作風格 profile（使用者提供 3–5 篇寫作樣本）。
- **Dependencies**：Phase 1（EgressGate、KB）、Phase 2（技能需求可作選題參考，非阻塞）。
- **Acceptance**：AC-3.x。
- **Testing**：brief 引文驗證、注入樣本、原創性門檻校準（以 10 篇人工判定）、機密測試集。
- **Security**：工作經驗素材只能來自 `allowed_for_public=1` 且 `confidentiality ≤ personal` 的 KB 條目。
- **External APIs**：LLM、（選配）Search API。
- **Risks**：LLM 草稿風格不自然 → 風格 profile + 人工修改；原創性門檻誤判 → 校準。

## Phase 4 — LinkedIn Publishing（P0）◐ 2026-12-07 骨架 + Mock（真實 OAuth/發文待 O-07）
- **Objective**：核准的文章一鍵發布，不重複、不遺失。
- **Scope**：Developer App 設定指南、OIDC、Posts（文字/單圖）、Documents（P1）、outbox、click 模式、排程提醒、token 到期提醒、成效手動輸入。
- **Dependencies**：Phase 3；**使用者建立 LinkedIn Developer App（需關聯 Company Page）並完成授權**。
- **Acceptance**：AC-4.x。
- **Testing**：mock 全流程（已完成）＋ 1 篇真實發布（使用者核准）＋ 驗證 `urn:li:person:{sub}`、`localhost` redirect、實際限額。
- **Security**：token 加密；冪等；不自動重試結果不明的請求。
- **External APIs**：LinkedIn OIDC + Share on LinkedIn。
- **Risks**：API 版本每年淘汰 → `LINKEDIN_API_VERSION` 設定 + 到期提醒；自動發文合規（OPEN_ITEMS O-04）。

## Phase 5 — Application Studio（P0/P1）✅ 2026-12-07（PDF ATS 驗證 T-07 待做）
- **Scope**：Tailored DOCX + PDF、真實性報告、版本管理（每份履歷存檔 + hash）、cover letter / recruiter message 草稿（P1）、手動追蹤器 UI。
- **Acceptance**：AC-5.x。**Risks**：PDF 在 Windows 的相依性（見 RESUME_GENERATION_RESEARCH 的建議方案）。

## Phase 6 — Gmail / Calendar Integration（P1）
- **Scope**：Google OAuth（Personal mode）、`gmail.readonly` 同步、分類 → 提議狀態、Calendar 面試事件與提醒。
- **Risks**：Personal mode 為一次性選擇；Gmail 屬 restricted scope，僅限個人使用。

## Phase 7 — Premium, Networking & Company Intelligence（P1）
- **Scope**：訂閱方案設定生效、每週手動指標表單、InMail 帳本與排序、Profile 建議、聯絡人 CRM + follow-up、公司研究報告、簽證擔保名單比對（UK/NL/US 公開資料）。

## Phase 8 — Learning & Interview Studio（P1/P2）
- **Scope**：技能缺口 → 學習計畫；完成學習 → KB + 主題候選；JD 題庫、STAR（綁 verified 故事）、文字模擬面試 + 評分、詞彙表。

## Phase 9 — Career Analytics（P1/P2）
- **Scope**：漏斗、回覆率、履歷版本表現、文章成效 vs 主題/類型/圖片/時段（描述性，標示樣本數與「相關≠因果」）、市場技能需求趨勢。

## Phase 10 — Production Hardening & Optimization（P2/P3）
- **Scope**：還原演練自動化、效能（FTS5 索引）、依賴更新流程、可選 VPS 部署、可選 MongoDB Atlas Vector Search 展示模組、語音模擬面試、AI 封面圖。

---

## 優先度總覽

| 優先度 | 內容 |
|---|---|
| P0 | KB + 匯入、EgressGate、職缺抓取/匹配、Content brief/review/核准、技術圖、LinkedIn click 發布、tailored DOCX、手動追蹤 |
| P1 | LLM 輔助 JD 抽取、選題推薦、文件貼文、成效手動輸入、PDF、cover letter、Gmail 分類、公司研究、InMail/人脈、學習、面試題庫、分析儀表板 |
| P2 | 自動排程發文（若合規確認）、Calendar、模擬面試評分、remote 平台來源、匯入 mongodb-dba-trainer |
| P3 | AI 封面圖、語音面試、雲端部署、MongoDB Atlas 展示模組、雙語介面 |
