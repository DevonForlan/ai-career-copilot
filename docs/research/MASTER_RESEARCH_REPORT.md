# Master Research Report — AI Career Copilot（Phase 0）

> 研究日期：2026-12-06｜方法：Evidence-first（官方文件 + 實測 probe + 可執行 PoC）｜來源索引：[`SOURCE_REGISTRY.md`](SOURCE_REGISTRY.md)（約 375 筆）
> 本報告為 AI 協助產出之研究彙整，依公司政策須經人工審閱後才能作為決策依據；所有價格為查詢當日官方頁面數字，非正式報價；本報告不構成法律意見。

## 1. 結論摘要（TL;DR）

1. **最有價值、也最可行的是「職缺探索 + 可解釋匹配」**：Greenhouse / Lever / Ashby 的公開 job board API 免金鑰可用，研究探測驗證 49 家目標公司 board，本 session PoC 對 MongoDB、Elastic、Redis、Spotify 實抓 936 筆並完成標準化與評分。（VERIFIED，實測）
2. **LinkedIn 自助 API 只能「發文」**：Sign In with LinkedIn (OIDC) + Share on LinkedIn（`w_member_social`）可發布文字/圖片/文件/影片貼文；**無 analytics、無 refresh token（60 天重新授權）、無法讀回自己的貼文、無冪等鍵、無原生排程欄位**。（VERIFIED）
3. **LinkedIn Premium 不提供任何 API 權限**；27 項 Premium 功能全部只能分類為 Manual / Assisted / Export / Independent Equivalent / Not Available。Job fit、resume 協助、company insights 可以用公開 JD + 已驗證經歷自建等效功能。（PARTIALLY VERIFIED——LinkedIn 未明文否認，但所有權限頁都只綁 App 產品）
4. **合規風險點**：LinkedIn API Terms 有「use the APIs to automate posting」禁止條款 → 預設改為「排程提醒、使用者按下才發布」，全自動排程需使用者決定（D-010）。User Agreement §8.2 禁止爬蟲、bot、瀏覽器外掛自動化 → 拒絕 Easy Apply bot / auto-apply / JobSpy。（VERIFIED）
5. **資料安全的關鍵發現**：Gemini API 免費層會用提示詞改善產品且可能人工審閱 → 只能處理 `public` 資料；OAuth token 超過 Windows Credential Manager 單筆 2560 bytes 上限 → token 加密存 DB、只把金鑰放 Credential Manager；個人私有 repo 沒有 GitHub secret scanning → 本機 pre-commit 掃描為 P0。（VERIFIED / PARTIALLY VERIFIED）
6. **技術架構**：Python + FastAPI + Jinja2/HTMX + SQLite（FTS5）+ 自建狀態機 + 薄 Provider 介面 + Windows Task Scheduler。不需要 Docker、WSL、Agent 框架、Vector DB、LiteLLM（2026 年兩次 PyPI 供應鏈事件）。
7. **成本**：Option A ≈ US$0/月、**Option B（建議起點）≈ US$14/月**、Option C ≈ US$51/月（加 Premium Career ≈ US$91）。（估算，見 COST_ANALYSIS）
8. **市場空缺**：ATS 關鍵字比對、AI 改寫、追蹤器、LinkedIn 草稿/排程已商品化；**「每個技術主張可追溯來源 + 只用已驗證經歷 + 可解釋匹配 + 簽證狀態不推論 + 內容↔職缺循環 + 送 LLM 前的機密攔截」**是技術專才的真實缺口，也是本專案的差異化與 Portfolio 亮點。

## 2. 研究範圍與完成度

| 領域 | 文件 | 完成度 | 主要證據類型 |
|---|---|---|---|
| 市場與競品 | MARKET_RESEARCH、COMPETITOR_ANALYSIS | 完成（26 個產品；部分價格頁無法自動讀取） | 官網/價格頁 |
| 開源專案 | OPEN_SOURCE_EVALUATION | 完成（10 個領域矩陣 + 本機安裝實測 4 項） | gh api、PyPI、實測 |
| 內容自動化 | CONTENT_AUTOMATION_RESEARCH | 完成（~60 個 feed 實測，41 個可用） | 實測 + 文件 |
| AI Workflow | AI_WORKFLOW_EVALUATION | 完成（含依賴數 dry-run、sqlite-vec 實測） | 文件 + 實測 |
| LinkedIn | API_FEASIBILITY、FREE_PREMIUM_COMPARISON、PREMIUM_FEATURE_MATRIX、NETWORKING | 完成（未建立 Developer App，無真實呼叫） | 官方文件 |
| 職缺 | JOB_SOURCE_EVALUATION、JOB_MATCHING_RESEARCH | 完成（~150 次 probe） | 實測 |
| 履歷/面試/學習 | RESUME_GENERATION、INTERVIEW_ASSISTANT、LEARNING_INTELLIGENCE | 完成（部分證照價格待人工確認） | 文件 + 實測 |
| 圖片 | IMAGE_GENERATION_RESEARCH | 完成 | 文件 + 實測 |
| 安全合規 | SECURITY_COMPLIANCE_RESEARCH | 完成（21 項威脅模型） | 官方條款/法規 |
| 成本 | COST_ANALYSIS | 完成（3 方案，含 token 假設） | 官方價格頁 |

## 3. 各模組可行性結論

| 模組 | 可行性 | 整合方式 | 關鍵限制 |
|---|---|---|---|
| A Content Studio | 高 | LLM + RSS/GitHub Atom/arXiv + LinkedIn Posts API | MongoDB Server release notes / Atlas changelog 無 feed → 需頁面變更偵測；成效只能手動/匯出 |
| B Job Discovery | **很高** | 公開 ATS API | Workday 無公開 API；亞太/日本企業覆蓋不足；Greenhouse 列表無薪資（需單筆 `pay_transparency=true`）；同一 board 內也有重複 |
| C Application Studio | 高 | 本機（python-docx、RenderCV/Typst） | Gmail 屬 restricted scope；Testing 模式 refresh token 7 天過期（Personal mode 可避免，但為一次性選擇） |
| D Premium Intelligence | 中（只能手動/等效） | Manual / Assisted / Equivalent | 無任何 API |
| E Learning | 中 | 手動 + 公開課程目錄 | LinkedIn Learning API 僅企業/LMS |
| F Interview | 中高 | LLM（文字優先）、faster-whisper（之後） | 無成熟開源工具，需自建 |
| G Networking | 中（只能草稿） | Assisted | 免費帳號每月僅 5 則個人化邀請備註（200 字）；Premium 300 字無限 |
| H Analytics | 中 | SQL views + 手動資料 | 樣本小，只做描述統計 |

## 4. 商業產品調查重點（詳見 COMPETITOR_ANALYSIS）

- **不採用/不整合任何商業產品**；多個產品的設計值得借鏡：Huntr（職缺看板、應徵包）、Teal/Jobscan（關鍵字比對表）、AuthoredUp（「see more」預覽、貼文類型分析、LinkedIn 封存匯入）、Supergrow（風格 profile、訪談式輸入）、Yoodli（口說練習回饋）。
- **Auto-apply 類（LazyApply 號稱每日 1,500 份、Simplify Autopilot、AIApply、JobCopilot）**：違反本專案原則且有帳號風險 → REJECT。Proxycurl 於 2025-07 在 LinkedIn 提告後關閉（PARTIALLY VERIFIED）。
- **依賴瀏覽器外掛的 LinkedIn 工具**（AuthoredUp、Taplio）有平台風險；EasyGen 已被收購停止註冊；原 Sonara 2024 關閉；Google Interview Warmup 已導向一般文章。
- 價格帶：求職工具約 $20–50/月；LinkedIn 內容工具約 $20–70/月（部分價格頁 403，需人工確認）。

## 5. 開源專案調查重點（詳見 OPEN_SOURCE_EVALUATION）

| 判定 | 專案 |
|---|---|
| ADOPT | RenderCV、Typst（PyPI）、python-docx、docxtpl（選配）、trafilatura、feedparser、RapidFuzz |
| ADAPT | Resume Matcher（Apache-2.0；ATS 分數程式、`keyword_forcing` 需使用者確認具備技能、PDF 回讀檢查） |
| INTEGRATE | D2 / Graphviz / Mermaid CLI（皆選配）、Playwright（僅本機 HTML 轉圖）、gitleaks、Presidio（選配第二層）、datasketch（之後）、faster-whisper |
| REFERENCE | JSON Resume（匯出格式）、Reactive Resume、OpenResume、LangGraph（checkpoint/interrupt 概念）、PydanticAI、Instructor、GPT Researcher、STORM、Postiz（只看其 LinkedIn API 程式） |
| REBUILD | 主履歷資料模型、真實性檢查、PDF 回讀檢查、匹配 rubric、research brief 引文驗證 |
| REJECT | JobSpy（爬 LinkedIn、宣傳 proxy 繞過封鎖）、AIHawk / ApplyPilot（auto-apply）、n8n（SUL 授權 + Node 服務）、CrewAI / AG2 / Microsoft Agent Framework（過重）、AutoGen（已封存）、LiteLLM（供應鏈事件）、WeasyPrint（Windows 需 MSYS2）、docx2pdf / pyresparser（停更） |

## 6. 可直接整合的官方 / 公開 API

| API | 用途 | 金鑰 | 狀態 |
|---|---|---|---|
| Greenhouse Job Board API | 職缺 | 不需 | ✅ live PoC |
| Lever Postings API | 職缺 | 不需 | ✅ live PoC |
| Ashby Public Job Posting API | 職缺（含薪資，視雇主） | 不需 | ✅ live PoC |
| SmartRecruiters / Workable / Recruitee / Personio | 職缺（按需） | 不需 | 研究已探測 |
| HN Algolia、Himalayas | 職缺補充 | 不需 | 研究已探測 |
| LinkedIn OIDC + Share on LinkedIn | 授權 + 發文（文字/圖片/文件/影片） | Developer App（需關聯 Company Page） | Mock PoC；**未真實驗證** |
| GitHub Releases Atom、MongoDB/Confluent/工程部落格 RSS、arXiv API | 選題/來源 | 不需 | 研究已探測 |
| UK sponsor register CSV、NL IND 名單、SEC data.sec.gov、GitHub org API、Wikidata | 公司研究/簽證訊號 | 不需（SEC 需聯絡 UA） | 研究已探測 |
| Anthropic / OpenAI / Gemini API、Ollama | LLM | 需要（Ollama 本機） | Anthropic adapter 已寫、未真實呼叫 |
| Brave Search（$5 免費額度）、Tavily、Jina Reader | 研究搜尋 | 需要/部分不需 | 未實作 |
| Gmail API（readonly）、Google Calendar API | 追蹤器 | OAuth | 延後（D-016） |

## 7. 無法直接整合的功能與替代方案

| 需求 | 為何不行 | 替代方案 |
|---|---|---|
| 文章成效/追蹤者/個人檔案瀏覽數 API | Community Management API 僅限登記法人商業用途 | 每週手動輸入；官方 Creator analytics XLSX / 貼文成效 CSV 匯入 |
| 讀回自己的貼文以對帳 | `r_member_social` 不開放新申請 | `needs_reconcile` + 人工確認（已實作） |
| Refresh token | 僅 MDP partner | 60 天到期前提醒重新授權 |
| Premium 功能（InMail、Who viewed、Top applicant…） | 無 API | 手動帳本、等效自建（rubric 匹配）、草稿輔助 |
| LinkedIn 職缺 | Job Posting API 為 ATS partner 用；爬取違反條款 | 直接抓公司 ATS；LinkedIn 職缺通知 Email（使用者自行訂閱）作補充 |
| Workday 職缺 | 無官方公開 API | 不自動化；手動加入或職缺通知 Email |
| LinkedIn Learning 課程資料 | 僅企業/LMS | 手動紀錄 + 證據 URL |
| 自動發 InMail / 邀請 / 訊息 | 條款禁止 | 只產生草稿與優先清單，使用者手動發送 |
| Reddit 選題 | 匿名 feed 404/429，API 需核准 | 不使用；以 HN Algolia、部落格、release notes 取代 |
| 2026-12-20 後 Connections 匯出 | 只剩姓名/URL/日期 | **使用者在 12-20 前先下載一次完整匯出** |

## 8. 建議技術架構（詳見 architecture/）

`FastAPI + Jinja2 + HTMX（127.0.0.1）` → `copilot/` 套件（jobs / matching / content / visuals / resume / publishing / tracker）→ `SQLite（WAL、FTS5、views）`；外部服務一律經 `providers/`（LLM 經 `EgressGate`）；對外動作一律經 `outbox`；排程由 Windows Task Scheduler 呼叫 CLI。不需要 vector search（MVP 規模下 FTS5 + 規則即可；sqlite-vec Windows wheel 實測可用，5,000×384 維暴力搜尋約 1.4 ms，作為未來選項）。

## 9. 建議 MVP 與部署

- **MVP**：KB（含 LinkedIn 匯出匯入）＋ 每日職缺抓取與可解釋匹配 ＋ Content Studio（brief→草稿→全套查核→技術圖→核准）＋ LinkedIn click 發布 ＋ tailored DOCX/PDF。約 5 週（估計）。詳見 MVP_SCOPE。
- **部署**：本機 Windows（`.venv` + `start.bat` + Task Scheduler），BitLocker，`PYTHONUTF8=1`。雲端為選配（Phase 10）。

## 10. 預估成本（月，2026-12-06 查詢；EST = 估算）

| 方案 | 月成本 | 涵蓋率 | 組成 |
|---|---|---|---|
| A Free/Minimal | $0 | ~70% | Ollama（個資）、Gemini 免費層（僅 public）、免費搜尋額度、程式化圖片 |
| **B Balanced（建議）** | **~$14 EST** | ~95% | Haiku 5.5（Batch，JD 抽取）+ Sonnet 5.5（寫作/客製化/面試練習）、免費搜尋額度 |
| C Advanced | ~$51 EST（+Premium Career ≈ $91） | ~100% | Opus 5.5 + Sonnet 5.5、付費搜尋、AI 封面、小型 VPS、網域 |

另：LinkedIn Premium（美金官方價）Career $39.99/月、Business $69.99、All-in-One $89.99（台灣價格 UNKNOWN）。Claude API 無免費層、最低儲值 $5；Gemini 3.8 Flash 付費價 2027-01-01 起加倍。
> 模型選擇注意：程式預設使用官方建議的 `claude-opus-5-5`；Option B 的 Haiku/Sonnet 分工是成本取捨，需使用者決定（D-020）。

## 11. 已完成的 PoC 與實測結果

| PoC | 結果 | 真實 / Mock |
|---|---|---|
| 公開職缺 API 抓取（4 boards） | 936 筆、HTTP 200、0.3–2.3 s | **真實** |
| 職缺標準化 + 去重 + 冪等 upsert | 通過；真實樣本合約測試通過 | 真實樣本 + 合成 |
| JD 解析（技能/年資/職級）+ 四態簽證 + 證據驗證 | 通過 | 合成 + 真實樣本 |
| 可解釋匹配 rubric-v1 | 合成排名合理；live 發現地點維度缺陷並修正 | 真實 + 合成 |
| Research brief（逐字引文驗證、注入樣本丟棄） | 4 claims → 保留 3、丟棄 1 | Mock LLM |
| 草稿 review（引用/數字/經歷宣稱/機密/原創性） | 好草稿通過、壞草稿五項全抓 | Mock LLM |
| Egress gate + 資料等級上限 + 稽核 | 通過 | Mock |
| 技術圖（SVG/Mermaid/DOT + 一致性） | 通過（一致性檢查成功抓出圖中「Source DB」未在文中提及） | 本機 |
| LinkedIn OAuth/Posts/outbox（冪等、429、逾時對帳、4xx、編輯後阻擋） | 通過 | **Mock**（未呼叫 LinkedIn） |
| Tailored resume + DOCX + 真實性報告 + 改寫檢查 | 通過；機密與未驗證條目被排除 | 合成 |
| Email 分類 + 狀態單調冪等 | 通過 | 合成 |
| RenderCV/Typst PDF、trafilatura、Word COM | 安裝與執行成功（研究 agent 於 scratchpad venv） | 本機實測 |

自動化測試：`python -m pytest` → **40 passed**（2026-12-06）。

## 12. 尚未驗證的假設

- 「使用者核准後由排程送出」是否構成 LinkedIn 條款中的 automate posting（解讀問題）。
- `urn:li:person:{sub}` 作為 author 是否在真實環境可用；`http://localhost` redirect 是否被接受；實際每日限額。
- `GET /rest/posts/{urn}` 僅靠 `w_member_social` 是否可讀（可能可用於對帳）。
- 規則式 JD 解析在真實資料上的 recall；簽證 regex 尚未用真實標註集校準。
- 原創性門檻（15% / 12 字）未經人工校準。
- 「see more」截斷長度（~210 字元）未經官方證實。
- SQLCipher Windows wheel 是否含 FTS5；Dependabot 是否對個人私有 repo 免費；Gemini 免費層配額。
- Word COM 在 Task Scheduler 無登入情境下是否可用。

## 13. 已知技術風險

| 風險 | 機率 | 影響 | 對策 |
|---|---|---|---|
| LinkedIn 條款或 API 版本變動 | 中 | 中 | click 模式；版本設定化 + 到期提醒（202601 於 2027-01-15 停用） |
| 公開 ATS API 條款不明確（為雇主職涯頁設計） | 低–中 | 中 | 個人、低頻、不再發布資料；保留來源連結 |
| 規則解析覆蓋率不足 → 匹配失準 | 中 | 中 | LLM 證據式抽取 + 標註集校準 |
| LLM 產生不實內容 | 中 | 高 | 引文逐字驗證、第一人稱經歷檢查、人工核准 |
| 機密以自然語言形式洩漏（regex 抓不到） | 低–中 | 高 | KB `allowed_for_llm` 旗標、去識別化素材、人工審閱 |
| Windows 編碼（cp950）問題 | 高 | 低 | `PYTHONUTF8=1` |
| Python TLS 於部分網站失敗（ind.nl） | 中 | 低 | `truststore` / `certifi` |
| 供應鏈攻擊（PyPI） | 低 | 高 | 最少依賴、pin 版本、pip-audit、拒絕 LiteLLM |

## 14. 需要使用者提供的資料或授權

見 [`../OPEN_ITEMS.md`](../OPEN_ITEMS.md)。最急迫：**2026-12-20 前下載 LinkedIn 完整資料匯出**；確認 LinkedIn 訂閱方案；決定發布模式（D-010）與預設模型/成本方案（D-020）。
