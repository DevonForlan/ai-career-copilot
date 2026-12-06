# 開源專案深度評估（Open Source Evaluation）

- 研究日期：2026-12-06
- 範圍：Resume、Job search、Agent/workflow、Research、Content/social、Visualization、Document generation、Security/PII、Text processing、Voice（面試用）
- 方法：每個 repo 都用 `gh api repos/OWNER/REPO`（stars / license / pushed_at / archived / language）與 `gh api repos/OWNER/REPO/releases/latest` 取得 metadata，並讀過 README；關鍵專案另讀了原始碼（例如 Resume Matcher 的 `services/ats.py`、`keyword_forcing.py`）。PyPI 版本來自 `https://pypi.org/pypi/<pkg>/json`。原始資料在 scratchpad，不在 repo 裡。
- 本機 PoC：RenderCV（含 Typst）、python-docx、trafilatura，外加 Word COM 的 DOCX→PDF 轉換（沒有安裝任何套件）。完整紀錄見 [`research/benchmarks/oss_install_probe.md`](../../research/benchmarks/oss_install_probe.md)。
- 來源清單：[`research/sources/oss_resume_interview.md`](../../research/sources/oss_resume_interview.md)
- **不以 stars 作為選擇依據。** 下文列出 stars 只是脈絡資訊；有幾個專案的 stars 成長速度異常，下文會另外標註。

## Verdict 定義

| Verdict | 意義 |
|---|---|
| **ADOPT** | 直接列入 `requirements.txt`，當作函式庫使用 |
| **INTEGRATE** | 當作外部工具或 CLI（子程序、獨立 binary）使用，或包在 provider 介面後面 |
| **ADAPT** | 在授權允許的前提下，移植或改寫部分程式碼／演算法（保留 attribution） |
| **REFERENCE** | 只參考其設計、資料模型或 prompt 模式，不引入程式碼 |
| **REBUILD** | 功能需要，但自己用 plain Python 寫一個簡化版比較划算 |
| **REJECT** | 不使用，原因見各項 |

評估欄位依序為：URL｜核心功能｜語言｜License｜最後 push｜最新 release｜Archived｜維護活躍度｜文件品質｜可自架｜API｜可擴充性｜安全疑慮｜Windows-native 相容性｜與我們 stack 的契合度｜主要限制｜Verdict。為了易讀，各領域先給比較矩陣，再給逐項說明。所有 metadata 都是 2026-12-06 的 **VERIFIED**（gh api 輸出），只有特別標註的項目例外。

---

## 1. Resume 領域

### 比較矩陣

| 專案 | 語言 | License | 最後 push | 最新 release | Archived | Windows-native | 契合度 | Verdict |
|---|---|---|---|---|---|---|---|---|
| RenderCV (`rendercv/rendercv`) | Python | MIT | 2026-10-31 | v2.8（2026-03-21） | 否 | **是（PoC 成功）** | 高 | **ADOPT**（PDF 渲染引擎） |
| JSON Resume (`jsonresume/jsonresume.org` monorepo) | JS/TS | MIT | 2026-12-06 | — | 否（舊 repo 已 archived） | n/a（只用 schema） | 中 | **REFERENCE**（schema 作為匯出格式） |
| `jsonresume/resume-schema` | JS | MIT | 2026-06-12 | v1.2.1（2024-08-06） | **是** | — | — | REFERENCE（已搬到 monorepo） |
| `jsonresume/resume-cli` | JS | MIT | 2026-12-02 | v3.0.8（2022-10-23） | **是** | 需 Node | 低 | REJECT（Node 依賴，已搬家） |
| Resume Matcher (`srbhr/Resume-Matcher`) | Python + Next.js | Apache-2.0 | 2026-12-06 | v1.4.0（2026-10-21） | 否 | 有 Windows 11 setup 說明 | **最高（FastAPI + SQLite）** | **ADAPT**（ATS 評分與 attested keyword 機制） |
| Reactive Resume (`reactive-resume/reactive-resume`，原 AmruthPillai) | TypeScript | MIT | 2026-12-03 | v6.1.2（2026-11-30） | 否 | 需 Docker/Node 才能自架 | 低 | **REFERENCE**（LinkedIn export 匯入對映） |
| OpenResume (`xitanggg/open-resume`) | TypeScript | AGPL-3.0 | 2024-10-29 | 無 release | 否（但約 2 年沒有 push） | 純瀏覽器 | 低 | **REFERENCE**（parser 啟發式；AGPL，不搬程式碼） |
| pyresparser (`OmkarPathak/pyresparser`) | Python | GPL-3.0 | 2023-09-13 | v1.0.6（2019-12-15） | 否（實質停更） | 舊 spaCy 版本 | 低 | **REJECT** |
| career-ops (`career-ops-hq/career-ops`) | JavaScript | MIT | 2026-12-06 | — | 否 | 需 Node + Playwright | 中 | **REFERENCE**（human-in-the-loop 與防捏造檢查） |
| ai-job-search (`ai-job-search-dev/ai-job-search`) | Python（Claude Code workflow） | MIT | 2026-12-04 | — | 否 | 需 MiKTeX + Bun | 中 | **REFERENCE**（drafter/reviewer 流程） |

### 逐項評估

**RenderCV** — https://github.com/rendercv/rendercv
- 核心功能：把 YAML 寫的 CV 透過 Typst 轉成 PDF，同時產出 `.typ`、Markdown、HTML、PNG。內建 9 個 theme（classic、engineeringresumes、sb2nov、moderncv、harvard 等），並提供 JSON Schema 供編輯器自動完成（README VERIFIED）。
- Stars 18,079；open issues 111；2026 年持續有 push。文件放在 docs.rendercv.com（mkdocs），README 的範例完整。
- 可自架：是，就是一個 CLI 加 Python 套件。API：CLI（`rendercv new` / `rendercv render`），也可以在 Python 裡呼叫。需要 Python >= 3.12（PyPI VERIFIED）。
- 可擴充性：可以用 YAML 的 `design:` 區塊調整 theme，也能寫自訂 Typst template。
- 安全：完全本機執行，不連網。PyPI 套件 `typst` 已內含 Typst 編譯器，**不需要另外安裝 Typst、LaTeX 或 GTK**（PoC VERIFIED）。
- Windows：PoC 成功，render 約 2 秒。**已知問題：** 在 cp950（繁中 Windows）主控台下，rich 輸出 `✓` 字元會丟出 `UnicodeEncodeError` traceback，但檔案其實已經產生。解法是設 `PYTHONUTF8=1` 或 `PYTHONIOENCODING=utf-8`（PoC VERIFIED）。
- 限制：資料模型以「呈現」為中心，沒有 evidence、verification、visibility 欄位。預設 theme 會在聯絡資訊列放 icon 字型，PDF 抽字後會出現 Private Use Area 字元（PoC 抽到 5 個），對 ATS 是雜訊，建議在 design 裡關閉 icon（`show_icons` 選項存在於產生的 YAML 中，VERIFIED）。此外 Typst 版面多半是單欄，但部分 theme 把日期和地點放在右側，抽字順序會變成「bullets 之後才出現地點與日期」（PoC 觀察到）。
- **Verdict：ADOPT**。用法是：我們自己的 master resume 資料模型（SQLite）→ 匯出 RenderCV YAML → `rendercv render` → PDF。RenderCV 只當渲染層，不當 source of truth。

**JSON Resume** — https://github.com/jsonresume/jsonresume.org （schema 在 `packages/schema`）
- 舊的 `resume-schema` 和 `resume-cli` repo 皆 **archived**，README 寫明「This repository has moved」到 monorepo；npm 套件名稱不變。CLI 已在 2026 年為 Node 18+「revived」（README VERIFIED）。monorepo 的 `packages/` 目錄包含 schema、resume-pdf、resume-themes、ats-validator、job-board 等（gh api VERIFIED）。
- 用途：業界最通用的 resume JSON 交換格式，Reactive Resume 也能匯入。
- **Verdict：REFERENCE**。把 JSON Resume 當成匯出／互通格式（`export --format jsonresume`），不當內部模型；我們需要的 evidence、verification 欄位放在 JSON Resume 不承認的擴充欄位裡，匯出時剝除。不引入 Node toolchain。

**Resume Matcher** — https://github.com/srbhr/Resume-Matcher
- 核心功能：從 master resume 針對 JD 做 tailoring、寫 cover letter、做 interview prep、管理 tailoring queue、計算 ATS score、做 ATS check（把 PDF 用 pdfminer 讀回來）。架構是 **FastAPI + Next.js + SQLite**，LLM 可接 Ollama 或各家 API，也提供 MCP server（README VERIFIED）。
- 原始碼閱讀（VERIFIED）：
  - `apps/backend/app/services/ats.py`（401 行）的 `WEIGHTS` 是 keyword_match 0.40、skills_coverage 0.20、title_match 0.15、section_completeness 0.15、date_consistency 0.10，**純程式碼，不呼叫 LLM**。
  - `keyword_forcing.py` 的 docstring 寫明：master resume 裡沒有的 keyword，必須使用者明確「I have this」（`attested`）才能加入；每個 keyword 只能進 skills 或 summary，外加最多兩行既有內容，「every replaced line must keep all its facts and add nothing but the keyword」。這和我們的 truthfulness 規則高度一致。
  - `ats_parse/` 下有 `extract.py`、`headings.py`、`roundtrip.py` 等，負責 PDF 回讀檢查。
- PDF 輸出採 headless Chromium via Playwright（README VERIFIED）。
- 限制：前端是 Next.js（違反我們的 UI 邊界），整體架構不能直接沿用。另外 README 有一段贊助廣告。
- **Verdict：ADAPT**。可移植的部分：ATS 評分公式的結構、PDF round-trip 檢查（改用 pypdf 或 pdfminer）、attested keyword 流程。Apache-2.0 允許移植，必須保留 NOTICE 和 attribution。不 fork 整個 app。

**Reactive Resume** — https://github.com/reactive-resume/reactive-resume
- repo 已從 `AmruthPillai/Reactive-Resume` 轉到 `reactive-resume` org（gh api 的 full_name VERIFIED）。v6 支援匯入 Reactive Resume JSON、JSON Resume、**LinkedIn data export**、PDF、Word，可匯出 PDF、DOCX、Markdown、JSON，並內建 ATS checker 與求職 tracker（README VERIFIED）。
- 自架需要 Docker 與 TypeScript stack，和我們「native Windows、不用 Docker」的邊界衝突。
- **Verdict：REFERENCE**。重點參考它的 LinkedIn data export → resume 欄位對映邏輯，我們也只走官方 data export 這條路。

**OpenResume** — https://github.com/xitanggg/open-resume
- 純瀏覽器的 resume builder 加 parser，AGPL-3.0，最後 push 是 2024-10-29，沒有 release。
- **Verdict：REFERENCE**。它的 parser 文章（用 feature scoring 判斷 section heading）可以借鏡。因為是 AGPL，不複製程式碼。

**pyresparser** — https://github.com/OmkarPathak/pyresparser
- 最後 release 是 2019-12-15，最後 push 是 2023-09-13，GPL-3.0，綁舊版 spaCy 和 nltk。實質已停止維護。
- **Verdict：REJECT**。我們自己就是資料來源，不需要「解析自己的履歷」。真的要做 ATS round-trip 檢查時，用 pypdf 抽字加自寫 heading 偵測即可。

**career-ops** — https://github.com/career-ops-hq/career-ops （MIT，建立於 2026-04-04）
- README 宣告的原則：「The system never submits an application」、「It drafts the answer to every field; you review and click Submit. The script never POSTs」；另有程式碼層檢查：「stops a PDF whose numbers or facts appear in neither your CV nor your article digest」；CV 用 HTML + Playwright 產 PDF；Portal Scanner 掃 Ashby、Greenhouse、Lever、Wellfound（README VERIFIED）。
- 注意：gh 顯示 86,663 stars，對一個 8 個月大的專案來說成長異常。**不把 stars 當品質訊號。**
- **Verdict：REFERENCE**。值得參考的是「數字和事實必須出現在來源裡」的 deterministic 檢查，以及使用 ATS 公開 job board API（Greenhouse/Lever/Ashby），而不是爬 LinkedIn。

**ai-job-search** — https://github.com/ai-job-search-dev/ai-job-search （MIT）
- 一套建在 Claude Code 上的 workflow：`/setup → /scrape → /rank → /apply → /interview → /outcome`。CV 用 LaTeX 編譯（Windows 上用 MiKTeX，README 提到 pdflatex 在新版 MiKTeX 會遇到 fontawesome5 錯誤），ATS 可解析性檢查用 pypdf（README VERIFIED）。
- **Verdict：REFERENCE**。drafter-reviewer 雙階段生成、以及每次投遞都追蹤 outcome 的流程值得參考。LaTeX 在 Windows 上比 Typst 麻煩，這點也印證了選 RenderCV/Typst 的方向。

---

## 2. Job search 領域

| 專案 | 語言 | License | 最後 push | 最新 release | Archived | Windows | Verdict |
|---|---|---|---|---|---|---|---|
| JobSpy (`speedyapply/JobSpy`) | Python | MIT | 2026-11-20 | v1.5.0（2026-11-20） | 否 | 是（pure Python） | **REJECT**（LinkedIn、Indeed、Glassdoor 爬蟲）／REFERENCE（欄位 schema） |
| AIHawk (`feder-cr/Jobs_Applier_AI_Agent`，原 `Jobs_Applier_AI_Agent_AIHawk`) | Python | MIT | 2026-12-02 | jobs-latest（2026-11-04） | 否 | 是 | **REJECT** |
| ApplyPilot (`Pickle-Pixel/ApplyPilot`) | — | AGPL-3.0 | 2026-03-08 | — | 否 | — | **REJECT** |

**JobSpy** — https://github.com/speedyapply/JobSpy
- README（VERIFIED）寫著：「Scrapes job postings from LinkedIn, Indeed, ZipRecruiter, Glassdoor, SEEK…, Naukri, HelloWork, Bayt & BDJobs」，以及「Proxy support to bypass blocking」，還有 `linkedin_fetch_description`、`linkedin_company_ids` 參數。
- ToS 評估：爬 LinkedIn 直接違反本專案的硬規則（CLAUDE.md：「Never scrape linkedin.com」）。「用 proxy 繞過封鎖」本身就是規避網站技術措施的意圖，Indeed 和 Glassdoor 的使用條款通常也禁止自動化擷取（各站 ToS 未逐一閱讀，**PARTIALLY VERIFIED**）。
- **Verdict：REJECT**（不列入依賴，也不在 provider 中呼叫）。可 REFERENCE 它的輸出欄位（`site, title, company, location, job_type, interval, min_amount, max_amount, job_url, description`），作為我們 `jobs` 表的欄位參考。合規的職缺來源應該是 Greenhouse、Lever、Ashby 的公開 job board API、公司 careers RSS，或使用者手動貼上 JD（由 job-search 研究文件負責）。

**AIHawk / Jobs_Applier_AI_Agent** — https://github.com/feder-cr/Jobs_Applier_AI_Agent
- README 的定位（VERIFIED）：「An AI job application bot: automated job search, then it auto-applies to the jobs that match your resume, while you sleep」，並以 Firefox 自動填表送出。README 頂端有住宅 proxy 的贊助廣告。媒體報導包括 Business Insider「risks, inaccuracies, mistakes」與 The Verge「think like spammers」（標題 VERIFIED，內文未讀）。
- **Verdict：REJECT**。理由如下：
  1. 違反「Human approval before anything leaves the machine」與「never automate Easy Apply」兩條硬規則。
  2. 大量投遞會傷害個人品牌，與「Apply better to fewer」的策略相反。
  3. 搭配住宅 proxy 的使用情境，意味著規避平台的反自動化措施。
  4. LLM 自動回答表單有捏造經歷的風險。

  唯一可參考的是 README 的「resume → search query」轉換概念，但不需要讀它的程式碼。

**ApplyPilot**（搜尋 `gh search repos ApplyPilot`）
- `Pickle-Pixel/ApplyPilot`（AGPL-3.0，1,889 stars，最後 push 2026-03-08），描述是「AI agent that applies to jobs for you. Any site. Any form.」；另有多個同名 fork。
- **Verdict：REJECT**，理由同 AIHawk（自動投遞），且是 AGPL。

---

## 3. Agent / workflow 領域

DECISION 邊界（CLAUDE.md）：「Workflows: plain Python state machines persisted in SQLite. No LangGraph/CrewAI/AutoGen unless a DECISION_LOG entry says otherwise.」以下評估是要確認有沒有新證據足以推翻這個決定。**結論是沒有。**

| 專案 | License | 最後 push | 最新 release | Archived | 狀態摘要 | Verdict |
|---|---|---|---|---|---|---|
| LangGraph (`langchain-ai/langgraph`) | MIT | 2026-12-06 | 1.2.25（2026-12-01） | 否 | 很活躍，531 open issues | **REFERENCE**（checkpoint 與 interrupt 模式） |
| CrewAI (`crewAIInc/crewAI`) | MIT | 2026-12-04 | 1.15.50（2026-12-04） | 否 | 很活躍，release 頻繁，Python <3.14 | **REJECT** |
| AutoGen (`microsoft/autogen`) | CC-BY-4.0（repo 層級，程式碼為 MIT，PyPI 標示 MIT） | 2026-11-12 | python-v0.7.5（2025-09-30） | **是** | README：「Project archived and no longer maintained… not providing bug fixes, security fixes」，指向 Microsoft Agent Framework | **REJECT** |
| AG2 (`ag2ai/ag2`) | Apache-2.0 | 2026-12-05 | v1.4.0（2026-11-29） | 否 | v1.0 起改為 protocol-driven 框架，舊 `autogen` namespace 移到 `ag2ai/ag2-classic` | **REJECT** |
| Microsoft Agent Framework (`microsoft/agent-framework`) | MIT | 2026-12-06 | python-1.26.0（2026-11-13） | 否 | AutoGen 與 Semantic Kernel 的官方後繼（README 提供兩者的 migration guide）。gh api 回傳 178 stars，與其定位不符，原因未知（**UNVERIFIED**） | **REJECT**（不需要） |
| PydanticAI (`pydantic/pydantic-ai`) | MIT | 2026-12-06 | v2.79.0（2026-12-04） | 否 | 很活躍，release 極頻繁 | **REFERENCE** |
| Instructor (`567-labs/instructor`) | MIT | 2026-12-03 | v1.18.0（2026-11-26） | 否 | 活躍 | **REFERENCE**（可選 ADOPT） |
| n8n (`n8n-io/n8n`) | Sustainable Use License（gh 顯示 NOASSERTION） | 2026-12-06 | n8n@3.4.4（2026-12-04） | 否 | 很活躍 | **REJECT** |

- **LangGraph**：它的 durable checkpointer、`interrupt()`（human-in-the-loop）、thread id 概念，正好對應我們需要的「approval gate + 可續跑的 workflow」。但我們用一張 `workflow_runs(state, step, payload_json, approved_at)` 表加上一個 Python transition table 就能做到，引入 LangGraph 會連帶引入 langchain-core 的依賴與抽象層。→ REFERENCE。
- **CrewAI**：role-based multi-agent，抽象層重、release 頻率極高（每週都有），API 變動風險大，單人工具不需要多代理協作。→ REJECT。
- **AutoGen**：已 archived，不再提供安全修補。→ REJECT。
- **AG2**：v1.0 大改 API（舊 namespace 搬出去），穩定性風險高。→ REJECT。
- **Microsoft Agent Framework**：偏 Azure 生態，對單人 Windows 工具過重。→ REJECT。
- **PydanticAI**：型別安全的 agent 與 tool 定義，但 v2.x 版號每週跳動，依賴面廣。我們的 provider 介面只需要 `complete(messages) -> text` 和 `complete_json(messages, schema) -> dict`。→ REFERENCE。
- **Instructor**：用 Pydantic model 做 structured output，加上 validation retry。目前 Anthropic 與 OpenAI SDK 都已原生支援 JSON schema 或 tool-use 形式的 structured output，自己寫「Pydantic 驗證 + 重試一次」大約 30 行。→ REFERENCE；若之後 provider 數量變多再考慮 ADOPT。
- **n8n**：LICENSE.md（VERIFIED）寫明「You may use or modify the software only for your own internal business purposes or for non-commercial or personal use. You may distribute the software or provide it to others only if you do so free of charge for non-commercial purposes」，`.ee.` 檔案另需 Enterprise License。**影響**：個人使用合法，但它不是 OSI 開源授權；如果本專案將來作為作品集公開並附帶 n8n workflow，問題不大，若轉成商業服務則受限。更大的問題在技術面：它是 Node 服務加上自有 DB，與「plain Python + Task Scheduler」的架構衝突。→ REJECT。

---

## 4. Research 領域

| 專案 | License | 最後 push | 最新 release | 狀態 | Verdict |
|---|---|---|---|---|---|
| GPT Researcher (`assafelovic/gpt-researcher`) | Apache-2.0（GitHub）／PyPI 標 MIT，**授權標示不一致** | 2026-11-28 | v3.8.0（2026-11-09）；PyPI `gpt-researcher` 0.17.0 | 活躍 | **REFERENCE** |
| STORM (`stanford-oval/storm`) | MIT | 2025-09-30 | v1.1.0（2025-01-23）；PyPI `knowledge-storm` 1.1.1（2025-09-29） | 維護放緩（超過 14 個月沒有 push） | **REFERENCE** |

- **GPT Researcher**：planner 先產生子問題，再平行搜尋與爬取，最後彙整成附引用的報告。依賴龐大（langchain 生態），而且會自動抓取外部網頁，這屬於 untrusted input，所以只參考它的「子問題 → 來源 → 引用」流程，用我們的 search provider 加 trafilatura 自行實作。授權標示不一致這點也值得記錄。
- **STORM / Co-STORM**：模擬多視角提問來產生 Wikipedia 風格長文的大綱（論文 arXiv:2402.14207）。可 REFERENCE「perspective-guided question asking」的手法，用來產生 LinkedIn 長文大綱。依賴 dspy，而且維護已放緩。

---

## 5. Content / social 領域

| 專案 | License | 最後 push | 最新 release | 需求 | Verdict |
|---|---|---|---|---|---|
| Postiz (`gitroomhq/postiz-app`) | AGPL-3.0 | 2026-12-04 | v2.26.1（2026-12-01） | Prisma + PostgreSQL，Docker 自架 | **REJECT**（自架）／**REFERENCE**（LinkedIn 官方 API 整合程式碼） |

- Postiz 是社群排程發文平台，支援 LinkedIn 等平台，有 Public API 與 MCP（README VERIFIED）。需要 PostgreSQL 與 Docker，和 native Windows、SQLite 的邊界衝突。AGPL 也意味著不能把它的程式碼併入我們的 repo 而不開源。README 還有住宅 proxy 贊助（RapidProxy），和我們的合規立場不符。可以參考它如何呼叫 LinkedIn 官方 Posts API（OAuth scope、圖片上傳流程），但只讀不抄。

---

## 6. Visualization 領域（技術貼文配圖：架構圖、流程圖）

| 工具 | 語言／形式 | License | 最後 push | 最新 release | Windows-native | 執行需求 | Verdict |
|---|---|---|---|---|---|---|---|
| D2 (`d2lang/d2`，原 terrastruct/d2) | Go 單一 binary | MPL-2.0 | 2026-12-06 | v0.10.1（2026-11-30） | 是（官方提供 Windows release；未本機測試） | 無 | **INTEGRATE**（首選） |
| Graphviz（`dot`）＋ Python `graphviz` 套件（`xflr6/graphviz`） | C binary + Python wrapper | EPL（Graphviz 本體，**UNVERIFIED**）／MIT（wrapper） | wrapper 2026-10-24；PyPI 0.21（2025-06-15） | — | 是（需安裝 Graphviz） | dot binary | **INTEGRATE**（備案） |
| Mermaid CLI (`mermaid-js/mermaid-cli`) | Node + Puppeteer | MIT | 2026-12-06 | 12.2.0（2026-11-02） | 可，但需 Node 與 Chromium | Node | **INTEGRATE（可選）** |
| PlantUML (`plantuml/plantuml`) | Java | LGPL-3.0（另有多授權版本） | 2026-12-05 | v1.2026.10（2026-11-11） | 可，但需 JRE | Java | **REJECT**（多一個 JVM 依賴） |
| Kroki (`yuzutech/kroki`) | 服務（Java + 多 container） | MIT | 2026-12-01 | v0.37.1（2026-11-23） | 自架需 Docker | Docker | **REJECT**（自架）；公開的 kroki.io 會把圖原始碼送到外部，不得用於 confidential 內容 |
| diagrams (`mingrammer/diagrams`) | Python（底層呼叫 Graphviz） | MIT | 2026-12-05 | v0.25.1（2025-11-22） | 是（需 Graphviz） | Graphviz | **INTEGRATE（可選）**：雲端架構圖 icon 很好看 |
| Playwright for Python (`microsoft/playwright-python`) | Python + Chromium | Apache-2.0 | 2026-12-04 | v1.65.3（2026-12-01） | 是 | 下載 Chromium | **INTEGRATE**（只在本機把 HTML 轉 PNG 或 PDF） |

- 建議：貼文配圖預設用 **D2**（單一 binary、文字原始碼可放版控、可由 LLM 產生再交給人審），雲架構 icon 圖用 diagrams 加 Graphviz，HTML 卡片或輪播圖用 Playwright 截圖。Playwright **只用來渲染本機 HTML**，絕不拿來操作 linkedin.com（硬規則）。
- 安全：LLM 產生的 D2 或 Mermaid 原始碼屬於不可信內容，渲染前不必執行任何 script，D2 和 Graphviz 都沒有執行任意程式碼的能力（Mermaid 在 headless 瀏覽器中執行，風險較高，因此列為可選）。

---

## 7. Document generation 領域

| 工具 | License | 版本／日期 | Windows-native | 執行需求 | 用途 | Verdict |
|---|---|---|---|---|---|---|
| Typst (`typst/typst`) ＋ PyPI `typst`（`messense/typst-py`） | Apache-2.0 | typst v0.15.1（2026-07-17）；PyPI typst 0.15.2（2026-11-05） | **是（PoC 成功，wheel 已內含編譯器）** | 無 | resume 與 cover letter 的 PDF | **ADOPT**（經由 RenderCV，或直接編譯自訂 .typ） |
| python-docx (`python-openxml/python-docx`) | MIT | 1.2.0（2025-06-16）；repo push 2026-08-01；562 open issues | **是（PoC 成功）** | 無 | DOCX 產生 | **ADOPT** |
| docxtpl (`elapouya/python-docx-template`) | LGPL-2.1 | 0.20.2（2025-11-13） | 是 | 無 | 以 Jinja2 標記的 Word 範本產生 DOCX | **ADOPT（可選）**：當作依賴使用時 LGPL 沒問題 |
| WeasyPrint (`Kozea/WeasyPrint`) | BSD-3-Clause | v70.0（2026-09-08） | **麻煩**：官方 Windows 文件要求 MSYS2 + `pacman -S mingw-w64-ucrt-x86_64-pango`，或改用 standalone exe（文件警告「regularly marked as malware by different antivirus companies」） | Pango DLL | HTML→PDF | **REJECT**（Windows 安裝負擔） |
| ReportLab | BSD | 5.1.3（2026-12-01） | 是（pure wheel） | 無 | 程式化排版 PDF | **REJECT**（版面要手刻座標，維護成本高）／ 已有 Typst |
| docx2pdf (`AlJohri/docx2pdf`) | MIT | PyPI 0.1.8（**2021-12-11**） | 是（透過 Word COM） | 已安裝的 MS Word | DOCX→PDF | **REJECT**（停更）。改為直接用 Word COM（PoC 成功，約 7.6 秒），或不轉換 |
| LibreOffice headless（`soffice --convert-to pdf`） | MPL-2.0 | — | 可（本機未安裝） | 約 350MB 安裝 | DOCX→PDF | **REFERENCE**（備案，未測試） |

完整的 PDF pipeline 建議見 [`RESUME_GENERATION_RESEARCH.md`](RESUME_GENERATION_RESEARCH.md)。

---

## 8. Security / PII 領域

| 工具 | License | 最後 push | 最新 release | Windows | Verdict |
|---|---|---|---|---|---|
| Presidio (`data-privacy-stack/presidio`，**原 `microsoft/presidio`，已轉移**) | MIT | 2026-11-28 | 2.2.366（2026-10-27）；Python 3.11–3.14 | 可（pure Python + spaCy model） | **INTEGRATE（可選、第二道防線）** |
| gitleaks (`gitleaks/gitleaks`) | MIT | 2026-11-25 | v8.30.1（2026-03-21） | 是（Go 單一 binary） | **INTEGRATE**（pre-commit 與 CI 掃描） |
| detect-secrets (`Yelp/detect-secrets`) | Apache-2.0 | 2026-04-02 | v1.5.0（**2024-05-06**） | 是 | **REFERENCE**（release 停在 2024） |

- **Presidio**：README 第一行寫「Presidio has moved to a new home!」，連到 `docs/project_transition.md`，gh api 的 full_name 也已是 `data-privacy-stack/presidio`（VERIFIED，轉移細節未讀）。功能是 context-aware 的 PII 偵測與匿名化，可自訂 recognizer。
  - 限制：預設 NER 需要 spaCy 模型（en_core_web_lg 數百 MB，**未本機測試**）。中文 PII 支援需另外配置。真正的風險其實不是「通用 PII」，而是 **公司特有的機密**（客戶名、內部 hostname、IP），這要靠自訂 deny-list 加 regex 才抓得到。
  - 建議：第一道防線用自寫的 `confidential_terms` 表加 regex（IPv4、FQDN、內部網域），在呼叫外部 LLM 前阻擋；Presidio 作為第二道（可選）防線，可加上 `PatternRecognizer` 使用同一份 deny-list。
- **gitleaks**：防止 `private/` 以外的地方誤 commit 秘密，用 pre-commit hook 或 `gitleaks git` 掃描。單一 exe，Windows 友善。

---

## 9. Text processing 領域

| 工具 | License | 版本／日期 | Windows | 用途 | Verdict |
|---|---|---|---|---|---|
| trafilatura (`adbar/trafilatura`) | Apache-2.0 | 2.4.0（2026-11-23） | **是（PoC 成功）** | 文章正文與 metadata 抽取（研究來源、JD 頁面） | **ADOPT** |
| feedparser (`kurtmckee/feedparser`) | BSD-2-Clause（PyPI；gh 顯示 NOASSERTION） | 6.0.14（2026-07-30） | 是 | RSS/Atom（技術部落格、公司 careers feed） | **ADOPT** |
| RapidFuzz (`rapidfuzz/RapidFuzz`) | MIT | 3.14.7（2026-12-01） | 是（有 wheel） | 公司名、職稱正規化與去重、skill 同義詞比對 | **ADOPT** |
| datasketch (`ekzhu/datasketch`) | MIT | v2.0.0（2026-07-05） | 是 | MinHash / LSH 近似重複偵測（職缺跨來源去重、貼文避免自我重複） | **INTEGRATE（延後）**：資料量在數千筆以內時，RapidFuzz 加 SQLite FTS5 就足夠 |

- trafilatura PoC：抓取並抽取 PEP 8 頁面，fetch 0.62 秒、extract 0.12 秒，輸出 44,349 字元的 Markdown，title 與 date metadata 都有正確抽出。urllib3 會發出 SOCKS 的 DependencyWarning（無害）。主控台用 cp950 印出 en-dash 時會亂碼，寫入 UTF-8 檔案則正常。
- 安全：抽出來的文字一律視為 untrusted data，只進入 LLM 的「資料」區塊，不得觸發任何 tool 或動作（硬規則）。

---

## 10. Voice（面試練習用，詳見 INTERVIEW_ASSISTANT_RESEARCH）

| 工具 | License | 最後 push | 最新 release | Windows | Verdict |
|---|---|---|---|---|---|
| faster-whisper (`SYSTRAN/faster-whisper`) | MIT | 2026-11-25 | v1.2.1（2025-10-31） | 是。CPU int8 可用；GPU 需 CUDA 12 + cuDNN 9（README VERIFIED） | **INTEGRATE（Phase 2，可選）** |
| openai/whisper | MIT | 2026-08-31 | v20250625 | 可（需 PyTorch，較慢） | REJECT（faster-whisper 較省資源） |
| Piper（`OHF-Voice/piper1-gpl`；舊 `rhasspy/piper` 已 archived） | **GPL-3.0**（新版）／MIT（舊版） | 2026-12-05 | PyPI piper-tts 1.9.0（2026-12-03） | 是 | **INTEGRATE（可選）**：以獨立程序呼叫，避開 GPL 傳染問題（法律解讀 **UNVERIFIED**） |
| Kokoro (`hexgrad/kokoro`) | Apache-2.0 | 2025-08-06 | PyPI 0.9.4（2025-04-05），Python <3.13 | 受限（**Python 3.13 不支援**） | REFERENCE |
| edge-tts (`rany2/edge-tts`) | gh NOASSERTION（PyPI 未標） | 2026-12-05 | 7.4.2 | 是 | **REJECT**：使用的是未公開的 Microsoft Edge 線上朗讀端點，非官方 API，ToS 不明 |

---

## 總 Verdict 表

| 專案 | Verdict |
|---|---|
| RenderCV | ADOPT |
| Typst（PyPI `typst`） | ADOPT |
| python-docx | ADOPT |
| docxtpl | ADOPT（可選） |
| trafilatura | ADOPT |
| feedparser | ADOPT |
| RapidFuzz | ADOPT |
| Resume Matcher | ADAPT |
| D2 | INTEGRATE |
| Graphviz / diagrams | INTEGRATE（可選） |
| Mermaid CLI | INTEGRATE（可選） |
| Playwright（只渲染本機 HTML） | INTEGRATE |
| gitleaks | INTEGRATE |
| Presidio | INTEGRATE（可選，第二道防線） |
| datasketch | INTEGRATE（延後） |
| faster-whisper | INTEGRATE（Phase 2） |
| Piper TTS | INTEGRATE（可選，獨立程序） |
| Word COM（DOCX→PDF） | INTEGRATE（可選） |
| JSON Resume schema | REFERENCE（匯出格式） |
| Reactive Resume | REFERENCE |
| OpenResume | REFERENCE |
| career-ops | REFERENCE |
| ai-job-search | REFERENCE |
| LangGraph | REFERENCE |
| PydanticAI | REFERENCE |
| Instructor | REFERENCE |
| GPT Researcher | REFERENCE |
| STORM | REFERENCE |
| Postiz | REFERENCE（只讀 LinkedIn API 用法）／自架 REJECT |
| detect-secrets | REFERENCE |
| LibreOffice headless | REFERENCE（備案） |
| Kokoro | REFERENCE |
| Master resume 資料模型、truthfulness checker、ATS round-trip | REBUILD（自寫，參考 Resume Matcher 與 career-ops） |
| JobSpy | REJECT |
| AIHawk / Jobs_Applier_AI_Agent | REJECT |
| ApplyPilot | REJECT |
| n8n | REJECT |
| CrewAI | REJECT |
| AutoGen | REJECT（archived） |
| AG2 | REJECT |
| Microsoft Agent Framework | REJECT |
| PlantUML | REJECT |
| Kroki | REJECT |
| WeasyPrint | REJECT（Windows） |
| ReportLab | REJECT |
| docx2pdf | REJECT（停更） |
| pyresparser | REJECT |
| resume-cli | REJECT |
| openai/whisper | REJECT |
| edge-tts | REJECT |

## 主要結論

1. **Resume 與 PDF pipeline**：自有資料模型（SQLite）→ RenderCV YAML → Typst PDF。純 pip 安裝、不需 GTK、LaTeX 或 Docker，Windows 實測可用。DOCX 用 python-docx 從同一份資料直接產生，不要「PDF 轉 DOCX」或「DOCX 轉 PDF」來回轉換。
2. **最值得移植的程式碼來源是 Resume Matcher**（FastAPI + SQLite，Apache-2.0）：deterministic ATS score、PDF round-trip 檢查、`attested` keyword 機制。
3. **沒有新證據需要重開 agent framework 決策**：AutoGen 已 archived，AG2 剛大改 API，CrewAI 和 PydanticAI release 頻繁，都強化了「plain Python state machine」這個決定。LangGraph 的 checkpoint 與 interrupt 設計可以作為參考。
4. **所有自動投遞或爬蟲類專案（JobSpy、AIHawk、ApplyPilot）都 REJECT**，它們同時違反 LinkedIn 硬規則與 human-approval 規則。
5. **Windows 特有坑**：cp950 主控台編碼。所有 CLI 入口應在 Task Scheduler 與 `.bat` 中設定 `PYTHONUTF8=1`，並在程式中 `sys.stdout.reconfigure(encoding="utf-8")`。
