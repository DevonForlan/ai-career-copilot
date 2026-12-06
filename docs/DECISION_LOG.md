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
| D-010 | 2026-12-06 | 發布模式預設 `click`（使用者按下才發布）；`schedule` 全自動模式預設關閉 | **PENDING-USER** |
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
- **暫定**：預設 `click` —— 排程時間到時提醒，使用者按一下發布。`schedule` 模式程式已實作且有測試，但需使用者在了解風險後自行開啟。
- **使用者需決定**：接受 click 模式，或自行承擔風險開啟 schedule。見 OPEN_ITEMS O-04。

### D-014 Egress gate
- **證據**：Gemini API 免費層條款允許用提示詞改善產品並可能人工審閱，且明示勿提交敏感/個人資訊（VERIFIED）。台灣不在 EEA/UK/CH 例外內。
- **實作**：`EgressGate`（已測試）。

### D-015 履歷 PDF
- **證據**：OSS 研究實測 RenderCV 2.8 + typst 0.15.2 在本機 Windows 安裝成功、約 2 秒產出 PDF；WeasyPrint 需 MSYS2+Pango（REJECT）；docx2pdf 2021 後無更新（REJECT）；Word COM 可用但只適合互動情境。
- **注意**：cp950 主控台下 rich 輸出會拋 UnicodeEncodeError（檔案仍產出）→ 所有 .bat / 排程設定 `PYTHONUTF8=1`；預設主題的聯絡資訊 icon 會在 PDF 文字抽取中變成亂碼 → 關閉 `show_icons`。

### D-020 預設模型
- 依官方 claude-api 參考，預設 `claude-opus-5-5`。對大量、低難度任務（JD 抽取、分類）是否改用較便宜模型屬使用者的成本取捨，COST_ANALYSIS 提供試算；在使用者決定前程式預設不自動降級。
