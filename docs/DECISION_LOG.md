# Decision Log

格式：ID ｜ 日期 ｜ 決策 ｜ 狀態（ACCEPTED 暫定可推翻 / PENDING-USER 需使用者決定 / SUPERSEDED）｜ 依據 ｜ 重新評估條件。
重開已關閉的決策時，必須在此新增條目並附上新證據。

| ID | 日期 | 決策 | 狀態 |
|---|---|---|---|
| D-001 | 2026-12-06 | 主要語言 Python 3.12+ | ACCEPTED |
| D-002 | 2026-12-06 | Web：FastAPI + Jinja2 + HTMX，無前端框架/build pipeline | ACCEPTED |
| D-003 | 2026-12-06 | DB：SQLite + stdlib sqlite3 + 手寫 SQL，不用 ORM；統計用 view | ACCEPTED |
| D-004 | 2026-12-06 | Workflow：自建 SQLite 持久化狀態機，不採 Agent 框架 | ACCEPTED |
| D-005 | 2026-12-06 | LLM：薄 Provider Protocol + 官方 SDK adapter，不用 LiteLLM 等中介層 | ACCEPTED |
| D-006 | 2026-12-06 | 排程：Windows Task Scheduler + 短命 CLI，不用 Celery/APScheduler 常駐 | ACCEPTED |
| D-007 | 2026-12-06 | 職缺來源：Greenhouse / Lever / Ashby 公開 API + 使用者維護公司清單；拒絕 LinkedIn/Indeed/Glassdoor 爬取與 JobSpy | ACCEPTED |
| D-008 | 2026-12-06 | 匹配分數由 rubric 程式計算，LLM 只能提供附逐字證據的事實 | ACCEPTED |
| D-009 | 2026-12-06 | 技術圖：結構化 spec → 純 Python SVG + Mermaid/DOT 文字；AI 圖片不用於架構圖 | ACCEPTED |
| D-010 | 2026-12-06 / 12-07 | 發布模式 `click`（使用者按下才發布）；API 不提供定時/自動發布；排程用 LinkedIn 原生 composer | ACCEPTED（使用者 2026-12-07 確認） |
| D-011 | 2026-12-06 | 介面只做繁中；產出英文；不做完整雙語介面 | ACCEPTED |
| D-012 | 2026-12-06 | 不做登入系統：只綁 127.0.0.1 | ACCEPTED |
| D-013 | 2026-12-06 | 秘密：OAuth token 以 Fernet 加密存 SQLite，金鑰存 Windows Credential Manager | ACCEPTED |
| D-014 | 2026-12-06 | Egress gate 預設 block（非 redact）；每個 provider 有資料等級上限，Gemini 免費層 = public | ACCEPTED |
| D-015 | 2026-12-06 | 履歷：自有 KB 為真實來源；DOCX 用 python-docx；PDF 用 RenderCV（Typst，PyPI 自帶編譯器） | ACCEPTED |
| D-016 | 2026-12-06 | Gmail/Calendar 不進 MVP；MVP 期間以手動/貼上 Email 更新追蹤器 | ACCEPTED |
| D-017 | 2026-12-06 | Analytics：手動輸入 / 官方 CSV；不追求 partner-only API | ACCEPTED |
| D-018 | 2026-12-06 | 路線圖重排：Jobs 提前到 Phase 2 | ACCEPTED |
| D-019 | 2026-12-06 | 不使用 MongoDB 作主資料庫；保留為 Phase 10 選配展示模組 | ACCEPTED |
| D-020 | 2026-12-06 | 預設 LLM 模型：`claude-opus-5-5`（依 Anthropic 官方建議）；per-purpose 降級為使用者的成本決定 | PENDING-USER |
| D-021 | 2026-12-07 | 匹配 rubric-v2：權重調整 + 職稱排除/嚴格地點硬篩 + 非技術職降分 + role_fit 修正 | ACCEPTED |
| D-022 | 2026-12-07 | 編號 SQL migrations（`copilot/migrations/NNN_*.sql` + `schema_migrations`），取代單一 schema.sql | ACCEPTED |
| D-023 | 2026-12-07 | 發布三模式：手動/原生排程輔助（預設）、dry run（mock，不送出）、click 發布（需 token + 核准 hash + 確認碼） | ACCEPTED |
| D-024 | 2026-12-07 | 本機 Web 安全閘門：Host 白名單（防 DNS rebinding）+ 非 GET 需同源（防 CSRF）；不做登入 | ACCEPTED |
| D-025 | 2026-12-07 | 無金鑰時 Mock provider 產生擷取式 brief / 模板草稿，並在 UI 與內容中明示 MOCK | ACCEPTED |

---

## 詳細說明

### D-002 Web 框架
- **選項**：Streamlit、Gradio、React/Next.js、FastAPI+HTMX。
- **選擇理由**：需要多頁、表單、狀態機操作、人工核准流程——Streamlit/Gradio 的重跑模型不適合有狀態的審稿流程；React/Next.js 需要 Node build pipeline，對單人工具是額外維運。HTMX 讓伺服器端渲染也能有局部更新。與使用者另一專案（mongodb-dba-trainer：FastAPI + 原生前端）一致，降低心智負擔。
- **重新評估**：若需要大量即時互動元件（拖拉行事曆等）。

### D-003 SQLite
- **選項**：MongoDB（本機/Atlas）、PostgreSQL、SQLite。
- **理由**：單人、資料量小（數千職缺、數百文章）、需要單檔備份與零維運；FTS5 足以支援全文檢索；Vector search 在此規模不是必需（可用 FTS5 + 規則，或日後 sqlite-vec / Atlas）。
- **為何不用 MongoDB（即使是使用者專長）**：本機 MongoDB 增加服務維運；Atlas 讓個人機密資料上雲。展示 MongoDB 能力的最佳方式是「文章內容」與選配的 Atlas Vector Search 模組（D-019），而非把核心資料放上雲。

### D-004 自建狀態機（vs LangGraph / CrewAI / n8n / PydanticAI）
- **證據**：OPEN_SOURCE_EVALUATION / AI_WORKFLOW_EVALUATION——AutoGen 已封存、AG2 剛重寫 API、CrewAI 抽象偏向「角色扮演 agent」、n8n 為 Sustainable Use License 且需 Node 服務。我們的流程固定、需要人工 gate、要可在短命 CLI 中推進並 100% mock 測試。
- **借鏡**：LangGraph 的 checkpoint / interrupt 概念（已體現在 `workflow_event` 與 HUMAN_ONLY 轉換）。
- **重新評估**：出現真正需要模型自主規劃多步驟的功能（例如開放式公司研究 agent）。

### D-007 職缺來源
- **證據**：live probe 49 個公司 board 驗證成功（JOB_SOURCE_EVALUATION、research/benchmarks/job_source_probe.md）；本 session PoC 對 mongodb/elastic/redis/spotify 實抓 936 筆並成功評分。
- **限制**：Workday 無公開 API（不自動化）；亞太/日本大型企業覆蓋不足 → 以職缺通知 Email 補充。
- **使用方式**：每公司每日 1 次、序列、通用 UA、不重新發布資料。

### D-010 發布模式（需使用者決定）
- **背景**：原需求「已核准的文章可以根據排程透過官方 API 自動發布」。
- **衝突證據**：LinkedIn API Terms of Use 有「Use the Content or the APIs to automate posting」之禁止（SECURITY_COMPLIANCE_RESEARCH §1，VERIFIED 條文存在；其對「人工核准後排程」的適用範圍為 UNVERIFIED 的解讀問題）。
- **決定（2026-12-07）**：使用者在 Issue #2 指示「Keep approved click publishing default」。API 不提供定時/自動發布（outbox 的 `scheduled_for` 只用於重試退避）。需要排程時，系統提供核准後的文字，由使用者在 LinkedIn 原生 composer 排程（10 分鐘至 3 個月；官方功能，無條款疑慮）。詳見 D-023。

### D-014 Egress gate
- **證據**：Gemini API 免費層條款允許用提示詞改善產品並可能人工審閱，且明示勿提交敏感/個人資訊（VERIFIED）。台灣不在 EEA/UK/CH 例外內。
- **實作**：`EgressGate`（已測試）。

### D-015 履歷 PDF
- **證據**：OSS 研究實測 RenderCV 2.8 + typst 0.15.2 在本機 Windows 安裝成功、約 2 秒產出 PDF；WeasyPrint 需 MSYS2+Pango（REJECT）；docx2pdf 2021 後無更新（REJECT）；Word COM 可用但只適合互動情境。
- **注意**：cp950 主控台下 rich 輸出會拋 UnicodeEncodeError（檔案仍產出）→ 所有 .bat / 排程設定 `PYTHONUTF8=1`；預設主題的聯絡資訊 icon 會在 PDF 文字抽取中變成亂碼 → 關閉 `show_icons`。

### D-020 預設模型
- 依官方 claude-api 參考，預設 `claude-opus-5-5`。對大量、低難度任務（JD 抽取、分類）是否改用較便宜模型屬使用者的成本取捨，COST_ANALYSIS 提供試算；在使用者決定前程式預設不自動降級。

### D-021 匹配 rubric-v2
- **證據**：2026-12-06 live probe（936 筆）：地點權重 15% 時 Gurugram 現場職缺 72.8 分；"Manager" 類排名過高。2026-12-07 全量 live run（8,492 筆）又發現：(1) role_fit 把 "engineer" 當停用字，"Data Engineer" 退化為 `{data}`，"Community Engagement Manager, Data Centres" role_fit = 1.0；(2) JD 偵測不到任何技術技能時兩個技能維度給中性 0.5，非技術職平白得 22.5 分。
- **決定**：權重 req 0.35 / pref 0.10 / exp 0.15 / loc 0.20 / visa 0.10 / role 0.10；`exclude_title_keywords` 與 `strict_location` 為硬篩；遠端但限定其他地區 → 0.2；非目標國家且無遠端訊號 → 0.1（strict 時硬篩）；JD 無技術技能 → 技能維度 0.2；role_fit 只忽略年資字詞。均有回歸測試。
- **重新評估**：T-05 人工標註 50 筆後。

### D-022 Migrations
- **理由**：Phase 1 起需要在使用者既有資料上加欄位/表。單一 schema.sql 無法升級既有 DB。採 stdlib 可實作的最小方案：依檔名排序執行、每檔一個交易、`sqlite3.complete_statement` 切句（避免註解內分號誤切）。不引入 Alembic（需 SQLAlchemy，違反 D-003）。

### D-023 發布模式
- **手動 / 原生排程輔助（預設，永遠可用）**：複製核准文字 → LinkedIn 發文或用原生排程 → 回到系統按「Mark as published」。不需 API、不需 token。
- **Dry run**：顯示將送出的 Posts API 請求（token 遮蔽），**不送出、不改狀態**；記錄一筆 workflow_event。
- **Click 發布**：需 (1) 真實 OAuth token（`w_member_social`）、(2) 核准 hash 與目前文字一致、(3) 使用者重新輸入由 hash 導出的 6 碼確認碼、(4) 設定 `publish_mode=click`。走 outbox（冪等鍵、needs_reconcile）。
- **不做**：API 定時/自動發布（API Terms §3.1 item 26）。

### D-024 本機 Web 安全閘門
- **威脅**：使用者瀏覽的惡意網站對 `http://127.0.0.1:8000` 送出表單（CSRF）或透過 DNS rebinding 讀取頁面。
- **控制**：middleware 只接受 Host 為 `127.0.0.1`/`localhost`；非 GET 請求若帶 Origin/Referer 必須為本機。伺服器只綁 127.0.0.1。皆有測試（`test_foreign_host_rejected`、`test_cross_origin_post_rejected`）。

### D-025 Mock provider
- **理由**：使用者尚未提供金鑰（O-03），但需要可操作的 Content Studio。Mock 以來源原句產生 brief（因此引用驗證可通過）、以模板產生草稿，開頭固定 `[MOCK DRAFT — …]`，UI 顯示 MOCK 標章；審查會照常標出原創性不足（逐字引用）——這是正確行為，提醒使用者改寫。

### D-026 Claude Code CLI provider（只送公開資料）
- **背景**：使用者要求在不擅自付費下測試真實 LLM（O-03）。研究：`research/CLAUDE_CODE_HEADLESS_RESEARCH.md`。
- **決定**：新增 `claude_cli` provider：`claude -p --output-format json --tools "" --strict-mcp-config --no-session-persistence --max-budget-usd`，在空的暫存資料夾執行（不載入專案 CLAUDE.md），子程序移除 `ANTHROPIC_API_KEY`（否則會改走按量計費）。`max_data_level="public"`：此登入可能是公司帳號，依公司政策個資/機密不得送出 → EgressGate 強制。每月上限 `monthly_usd_cap`（預設 US$5，依 `llm_audit.cost_usd` 加總）、單次上限 `per_call_usd`。
- **實證**：2026-12-07 公開合成句 1 次成功（7.3 s、US$0.000126）；`personal` 等級請求被擋。
- **未定**：預設 provider 仍為 mock，由使用者切換。

### D-027 匹配 rubric-v3：限定國家的遠端
- **證據**：live 9,114 筆中，"Remote - Canada"、"Remote, Germany" 類職缺因被視為「可在台灣遠端」而拿滿分地點 + 簽證分，排名前列；這類職缺通常要求當地居留/工作許可。
- **決定**：`remote_scope()`：home（含 home_country）/ global（anywhere、APAC、EMEA…或未指明國家）/ country。只有 home/global 視為不需簽證；country → 地點 0.8、簽證依 JD（未說明 0.4）並列為待確認。新增 `preferences.home_country="Taiwan"`。
- **結果**：≥60 分職缺 664 → 464；前段改為 Remote Global、新加坡/日本/澳洲實體職缺。

### D-028 既有履歷匯入：本機解析、一律未驗證
- **決定**：`kb/resume_import.py` 解析 DOCX/PDF/TXT/MD（雙語標題、PDF 私用區符號項目）；聯絡資訊區塊不匯入；所有紀錄 `unverified + private + allowed_*=0`；含 denylist 或**待審候選詞**者存為 confidential；匯入報告只含計數與區段名，不含內文。履歷內容不送任何 LLM（含 Claude Code 本身：CC 只看計數）。
- **年資**：由履歷工作期間聯集計算（5 年），標 `_tentative`，待本人確認。

### D-029 圖片貼文綁定核准
- 圖片（技術圖 SVG → 瀏覽器 canvas 轉 PNG，或上傳 PNG）存於 `data/images/`；核准時記錄圖片 sha256；核准後不可更換；live 發布前重新比對，不一致即拒絕。Dry run 列出 initializeUpload / PUT / Posts 三個步驟（不送出）。

### D-030 Gmail / Calendar 替代方案
- Calendar：本機 `calendar_entry` + `.ics` 匯出（不需 Google 授權、不發邀請）。Gmail：未連線，合成 mock 信箱走同一規則分類；真實整合時只用唯讀 scope（建議 gmail.metadata，必要時 readonly），永不申請 send/compose/modify，分類結果仍只「提議」。

## 第四輪（2026-12-09）

### D-031 多來源自動探索：只用網站公開給爬蟲的索引與官方 API
- **決定**：`content/discovery.py` 只用 robots.txt 宣告的官方 sitemap（MongoDB docs/blog）、GitHub Releases REST API、arXiv API、使用者設定的 RSS；不爬搜尋引擎、永不碰 LinkedIn。每次抓取走 `safe_fetch`：https、主機白名單、DNS 必須解析到公網 IP（每次重新導向都重驗）、3 MB 上限、逾時。sitemap 每天快取一次。
- **獨立性**：依「組織」而非網域計算（`org_of`；vendor 自己的 GitHub org，如 mongodb-js，視為同一組織）。只有單一組織時標 `INSUFFICIENT_INDEPENDENT_SOURCES`，不阻擋但寫入 extras 與匯出檔。
- **來源中的範例祕密**：官方文件的範例連線字串/金鑰會觸發 EgressGate（正確行為），因此抽取後先以 `<example-…>` 遮蔽再存。

### D-032 內容產生用獨立的「公開資料 gate」
- **決定**：`content.service.public_gate()`：`providers.content_llm`（預設 `claude_cli`、模型 claude-sonnet-5-5）只處理公開來源；provider 上限仍為 `public`，任何個人資料請求被擋。研究摘要只有在所有來源都是抓取的公開 URL 時才標 `public`；貼上的文字維持 `personal`。私人資料的主 provider 仍是 MOCK/本機。
- **LLM 交叉查核**標示為「同模型家族、非獨立查證」；決定性檢查（quote 逐字比對、引用、quality.py）才是門檻。

### D-033 rubric-v4：EMEA/Americas 不是「可從台灣遠端」
- **證據**：JD 標註（Agent A，test split 錯誤分析）指出 `GLOBAL_REMOTE` 含 emea/international。
- **決定**：只有 anywhere/worldwide/global/APAC/Asia(-Pacific) 視為可從台灣遠端；EMEA、Americas、Europe、international 視同限定國家。這是地理事實修正而非門檻調參，但因為發現來源是 test split，**remote_scope 的 test 指標此後不再是純 held-out**。
- **結果**（live 8,964 筆）：通過硬篩 2,130、≥60 分 441、≥75 分 9。

### D-034 品質評估器成為審查門檻（T-06）
- `content/quality.py`（9 個面向、16 組標註對、holdout 52/54）接入 `run_review`：`passed = 基本審查 AND quality`；評估器例外時一律不通過。未通過時 pipeline 依**具體發現**（無引用句、改寫過近、未知引用、經驗宣稱、過長）自動修訂 1 次，不使用模型自評。
- 修正兩個誤判：編號清單「1.」不是數字主張；圖的組合標籤（`$rankFusion / $scoreFusion`）與單複數（change stream/streams）。

### D-035 知識庫去重：本機多語 embedding + 規則、可復原合併
- `fastembed` + `paraphrase-multilingual-MiniLM-L12-v2`（Apache-2.0，ONNX，離線；只下載模型，資料不外送）。中英對照實測 0.875 vs 無關 0.189。
- migration 005：`kb_item.merged_into` + `kb_merge`（理由、分數、信心、狀態、決定者）。高信心（≥0.86 且無數字衝突；經歷需日期相同）自動合併、低信心待審；不刪除、不改驗證狀態；清單與 Master Resume 隱藏被合併者。
- 實際：39 組（19 組跨語言）→ 自動合併 26、待審 13。

### D-036 OCR 與 ATS 輸出
- OCR：pypdfium2 渲染 + Windows.Media.Ocr（內建、離線、en-US/zh-Hant-TW）；無信心分數 → 啟發式低信心標記；修正「一」誤讀為破折號、CJK 間空白。
- ATS：python-docx/docx2txt/pypdf/pdfminer.six 四個擷取器測召回率。發現兩個真實風險並修正：①Edge 以 Microsoft JhengHei 輸出 PDF 時「工、至、小」被映射成康熙部首（U+2F2F…）→ 中文改用 PMingLiU；②Calibri 連字（ﬁ）→ CSS 關閉 ligatures。ATS 報表新增「異體字」檢查。

### D-037 每日背景流程用 pythonw + Task Scheduler
- `copilot/ops/runner.py`：每步重試、同日續跑、鎖檔防重疊、JSONL 日誌；草稿產生預設關閉、MOCK 時不產生、受每月上限限制。排程改為直接執行 `pythonw.exe`（第三輪的 .bat 會閃出視窗，已移除舊工作）。實測一次：271 秒，exit 0，無視窗。
