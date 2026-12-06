# System Architecture

> 狀態：Phase 0 暫定架構（2026-12-06）。決策理由見 [`../DECISION_LOG.md`](../DECISION_LOG.md)。PoC 程式碼已實作本文件中標為 ✅ 的元件。

## 1. 設計原則

1. **單人、本機優先**：Windows 原生執行（不需 WSL / Docker），SQLite 單檔資料庫。雲端只是「之後可選」，不是前提。
2. **規則優先、LLM 補強**：會影響決策的數字（匹配分數、簽證狀態、機密判斷）由可測試的確定性程式碼產生；LLM 只做抽取、改寫、草稿，且輸出必須能被程式驗證（例如引文必須逐字存在於來源）。
3. **對外動作單一出口**：發文、寄信、送出申請只能走 `outbox`，且必須通過人工核准（綁定文字 hash）與冪等鍵。
4. **機密不出機器**：所有外部 LLM 呼叫都經過 `EgressGate`（掃描 + 資料等級上限 + 稽核紀錄）。
5. **外部內容 = 不可信資料**：JD、網頁、Email 只進入「讀取者」模型（無工具、只輸出結構化 JSON）；任何動作都由程式在人工核准後執行。
6. **每個外部服務都可替換**：LLM / 搜尋 / 職缺來源 / 圖片 / 發文都在 Provider 介面後面，並有 Mock 實作。

## 2. 元件總覽

```mermaid
flowchart LR
  subgraph UI["FastAPI + Jinja2 + HTMX (localhost)"]
    D[Dashboard] --- CS[Content Studio] --- JD[Job Discovery] --- AS[Application Studio] --- KB[Knowledge Base] --- ST[Settings]
  end
  subgraph CORE["copilot/ (Python package)"]
    WF["Workflows<br/>post / application state machines ✅"]
    JOBS["jobs: normalize ✅ / parse ✅ / dedup ✅"]
    MATCH["matching: rubric engine ✅"]
    CONTENT["content: brief ✅ / review ✅ / guards ✅"]
    VIS["visuals: spec → SVG/Mermaid/DOT ✅"]
    RES["resume: tailor ✅ / DOCX ✅ / PDF ⏳"]
    TRK["tracker: email classifier ✅"]
    OUT["outbox: idempotent publish ✅"]
  end
  subgraph PROV["providers/ (interfaces + mocks)"]
    LLM["LLM ✅ (EgressGate ✅)"]
    SRCH["Search ⏳"]
    JOBSRC["Job sources: GH/Lever/Ashby ✅"]
    LI["LinkedIn: OIDC + Posts ✅(mock)"]
    GOOG["Gmail/Calendar ⏳"]
  end
  DB[("SQLite<br/>data/copilot.db ✅")]
  PRIV[["private/<br/>real resume, denylist"]]
  SCHED["Windows Task Scheduler<br/>→ python -m copilot.cli ..."]
  UI --> CORE --> DB
  CORE --> PROV
  SCHED --> CORE
  PRIV -. read only .-> CORE
```

✅ = Phase 0 已有 PoC 與測試；⏳ = 已設計、未實作。

## 3. 執行模型

| 情境 | 觸發 | 做什麼 |
|---|---|---|
| 互動操作 | 使用者在 `http://localhost:8000` | 審稿、核准、編輯 KB、看職缺 |
| 每日職缺抓取 | Task Scheduler 每日 1 次 | `copilot jobs fetch` → normalize → upsert → parse → match |
| 每週主題掃描 | Task Scheduler 每週 1 次 | RSS / release notes / arXiv → 去重 → 候選主題 |
| 發文 | **預設：使用者在 UI 按「立即發布」**；排程只產生提醒 | outbox → LinkedIn Posts API（見 §6 合規注意） |
| Email 同步（Phase 5） | Task Scheduler 每小時 | Gmail readonly → classify → 提議狀態變更 |
| 備份 | Task Scheduler 每日 | `sqlite3 backup API` → `backups/` + 保留 30 份 |

不使用常駐 worker / Celery / Redis：所有背景工作都是「短命 CLI 指令」，狀態全在 SQLite，失敗可重跑（每個步驟都冪等）。

## 4. 資料流（三條主線）

### 4.1 Content loop
`topic candidates (RSS/release notes/職缺技能缺口/歷史表現)` → 使用者選題 → `source discovery` → `fetch + extract text` → **`research brief`（每條 claim 綁定逐字引文）** → `angle + outline` → `draft` → **`review`（引用解析 / 無引用的數字句 / 第一人稱經歷宣稱 / 機密掃描 / 原創性）** → 人工核准（綁定 hash）→ `visual`（同一份結構化 spec 生成圖）→ 發布 → 手動/CSV 匯入成效。

### 4.2 Job loop
`ATS public APIs` → normalize → fingerprint dedup → `job_fact`（每個事實附 JD 原句）→ **rubric 評分（可解釋）** → shortlist → Application Studio。
`v_skill_demand` / `v_skill_gap` 由 `job_fact` 即時計算，回饋到主題推薦與學習計畫。

### 4.3 Application loop
選定職缺 → tailor（只選 verified + allowed_for_resume 的條目）→ 真實性報告 → DOCX/PDF → 使用者自行送出 → tracker（Email 分類只「提議」狀態，且單調前進、按 message-id 冪等）。

## 5. 技術選型摘要

| 層 | 選擇 | 主要理由 | 備選 / 何時重新評估 |
|---|---|---|---|
| 語言 | Python 3.12+ | 使用者熟悉、AI/文件生態最完整 | — |
| Web | FastAPI + Jinja2 + HTMX | 單人後台不需要 SPA；無前端 build pipeline | 互動需求明顯超出 HTMX 能力時再談 |
| DB | SQLite（stdlib sqlite3、手寫 SQL、FTS5） | 零維運、單檔備份、規模（數千職缺/數百文章）遠低於上限 | 需要多裝置同步或 vector search 成為瓶頸時，評估 MongoDB Atlas（亦可作為 portfolio 展示模組） |
| Workflow | 自建狀態機（SQLite 持久化） | 流程固定、需要人工核准 gate、要可測試；框架帶來的抽象成本大於收益 | 出現真正開放式多步驟 agent 需求時評估 LangGraph（見 AI_WORKFLOW_EVALUATION） |
| LLM | Provider Protocol + 官方 SDK adapter | 避免單一廠商鎖定；不引入大型中介層 | — |
| 排程 | Windows Task Scheduler + CLI | 原生、免常駐程序 | 部署到 VPS 時改 systemd timer / cron |
| 文件 | python-docx（DOCX）；PDF 方案見 RESUME_GENERATION_RESEARCH | Windows 原生可用 | — |
| 圖 | 自建 spec → SVG（純 Python）+ Mermaid/DOT 文字輸出 | 不依賴 Node/Java/Graphviz；可驗證 | 需要複雜佈局時使用 Graphviz（若已安裝） |

## 6. 已知架構風險

| 風險 | 影響 | 對策 |
|---|---|---|
| LinkedIn API Terms 禁止「use the APIs to automate posting」 | 排程自動發文可能違反條款 | 預設「使用者按下才發布」；排程模式列為 OPEN_ITEMS 待使用者決定（見 DECISION_LOG D-010） |
| LinkedIn token 60 天、無 refresh token | 每 60 天需重新授權 | UI 到期前 7 天提醒；授權流程一鍵化 |
| 無法讀回自己的貼文 | 發文結果不明時無法自動對帳 | `needs_reconcile` 狀態 + 人工確認（已實作） |
| 規則式 JD 解析覆蓋率有限 | 技能漏抓 → 分數偏低 | LLM 抽取作為第二層，但事實必須通過 `verify_evidence`；以人工標註集校準 |
| Gemini 免費層會用提示詞訓練 | 個資外洩 | Provider `max_data_level="public"`（已實作） |
