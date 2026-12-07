# Module Design

每個模組列出：責任、主要介面、資料表、外部依賴、整合方式分類、Phase。程式碼位置以 `copilot/` 為根。

## 套件結構（目標）

```
copilot/
  migrations/, db.py           資料層 ✅
  cli.py                       Task Scheduler 進入點（Phase 1）
  web/                         FastAPI app + Jinja2 templates + HTMX（Phase 1）
  providers/
    llm.py                     LLMProvider Protocol, EgressGate, Mock, Anthropic ✅；OpenAI/Gemini/Ollama ⏳
    search.py                  SearchProvider（Brave/Tavily/Exa/mock）⏳
    jobsources.py              Greenhouse/Lever/Ashby/SmartRecruiters/... fetchers ⏳（PoC 在 poc/run_all.py）
    linkedin.py → publishing/  OIDC + Posts/Images/Documents ✅(mock)
    google.py                  Gmail readonly / Calendar ⏳
  kb/                          知識庫 CRUD、匯入（JSON Resume / LinkedIn export）⏳
  jobs/       normalize ✅  parse ✅
  matching/   engine ✅
  content/    guards ✅  brief ✅  workflow ✅  topics ⏳  sources ⏳  style ⏳
  visuals/    diagram ✅  cards ⏳
  resume/     render ✅（DOCX）  pdf ⏳
  publishing/ linkedin ✅  outbox ✅
  tracker/    email_classifier ✅
  interview/  ⏳   learning/ ⏳   networking/ ⏳   analytics/ ⏳
```

## Module A — Content Studio

| 子模組 | 責任 | 介面 | 狀態 |
|---|---|---|---|
| A1 Topic Discovery | 候選主題 = f(內容支柱, `v_skill_demand` 熱門技能, MongoDB/Kafka release notes, 歷史成效, 未重複) | `topics.suggest(n) -> [Topic(reason, evidence)]` | ⏳ 設計完成 |
| A2 Source Discovery | RSS/Atom/API 抓取、URL 正規化、去重（URL + content hash + simhash）、可信度評分 | `sources.discover(topic)`, `sources.fetch(url)` | ⏳ 來源清單見 `examples/sources.example.yaml` |
| A3 Insight Extraction | claim 抽取 + 逐字引文驗證、矛盾標記 | `brief.build_brief()` | ✅ |
| A4 Generation | outline → draft（風格 profile）→ review | `brief.review_draft()` | ✅ review；⏳ style |
| A5 Visuals | 結構化 spec → SVG/Mermaid/DOT、圖文一致性檢查；AI 圖片只用於抽象封面 | `diagram.to_svg/to_mermaid/to_dot/consistency` | ✅ |
| A6 Publishing | OIDC、Posts API、圖片/文件上傳、outbox | `linkedin.*`, `outbox.*` | ✅ mock |
| A7 Analytics | 手動/CSV 輸入、主題/類型/圖片/時段比較（描述性統計，非因果） | `analytics.post_summary()` | ⏳ |

## Module B — Job Discovery & Intelligence

| 子模組 | 責任 | 狀態 |
|---|---|---|
| B1 Discovery | 公開 ATS API（Greenhouse / Lever / Ashby 已在真實資料驗證；SmartRecruiters / Recruitee / Workable 見研究）；Remote 平台 API 作為補充 | ✅ 3 種 ATS live PoC |
| B2 Search Config | 目標國家/城市/職稱/關鍵字/薪資/Remote/簽證/語言/公司黑白名單 → `preferences` JSON（Settings 頁） | ✅ 資料結構（fixture） |
| B3 Matching | rubric-v1：必要技能 40%、加分技能 10%、經驗 20%、地點 15%、簽證 10%、職稱 5%；hard filter（明確不贊助、封鎖公司、嚴格地點）；每維度附證據 | ✅ |
| B4 Company Intelligence | 官方網站、工程部落格、SEC EDGAR、GitHub org、新聞 RSS、簽證擔保名單（UK sponsor register、NL IND、US H-1B LCA） | ⏳ 見 JOB_SOURCE_EVALUATION |

## Module C — Application Studio

| 子模組 | 責任 | 狀態 |
|---|---|---|
| C1 Master Resume | KB 中 `experience/achievement/project/cert` 條目（含證據、驗證、可見度）；可匯出 JSON Resume | ⏳（資料表 ✅） |
| C2 Tailoring | 只選 verified/self_reported 且 allowed_for_resume 的條目，依 JD 技能排序；LLM 改寫需通過 `check_rewrite`（不得新增數字/技能） | ✅ |
| C3 Application Package | cover letter / recruiter message / application answers 草稿，同樣受真實性檢查 | ⏳ |
| C4 Tracker | 狀態機、Email 分類（提議、單調、冪等）、Calendar 面試事件 | ✅ 分類器；⏳ Gmail |

## Module D — LinkedIn Premium Intelligence

研究結論：**沒有任何 Premium 功能可透過自助 API 取得**（LINKEDIN_PREMIUM_FEATURE_MATRIX）。設計：
- `subscription_plan` 設定（使用者確認後填入）→ 決定 UI 顯示哪些「人工輔助」功能（例如 InMail 額度欄位）。
- 手動輸入表單：每週 profile viewers / search appearances / post impressions。
- 獨立等效實作：job fit（= Module B rubric）、resume/cover letter 協助（= Module C）、company insights（= B4，使用公開資料）。
- InMail Intelligence：本地額度帳本 + 對象優先排序（適配分 × 公司吸引力 × 簽證狀態 × 對象相關性）+ 草稿；**發送由使用者在 LinkedIn 手動完成**。

## Module E–H

| 模組 | MVP 後的第一個切片 |
|---|---|
| E Learning | `v_skill_gap` → 學習項目（課程/證照/實作）→ 完成後產生 KB 條目與主題候選；可匯入 `mongodb-dba-trainer` 的進度匯出 |
| F Interview | 依 JD 產生題庫；STAR 故事必須連結 verified KB 條目；文字模擬面試 + rubric 評分；不做即時隱藏作弊助手 |
| G Networking | 聯絡人 CRM + 互動紀錄 + follow-up 提醒 + 草稿；完全手動發送 |
| H Analytics | SQL views：漏斗、回覆率、履歷版本表現、技能成長；描述性統計並標示樣本數 |

## 跨模組介面約定

- 所有 provider 實作 `Protocol`，以 `from_env()` 選擇；預設 `mock`。
- 所有會送出外部 LLM 的呼叫都以 `EgressGate` 包裝；`LLMRequest.purpose` 與 `data_level` 必填。
- 所有對外寫入動作 = `outbox` 一筆紀錄。
- 技能詞彙單一來源：`copilot/jobs/parse.py: SKILLS`（Phase 1 移到 `data/skills.yaml` 可由使用者擴充）。
