# Source Registry

所有研究來源的索引。逐筆來源（URL｜類型｜存取日期｜支持哪個結論）放在 `research/sources/` 各主題檔，避免單一巨型檔案；本文件說明分類、可信度規則與各主題檔的範圍。存取日期皆為 2026-12-06（除非另註）。

## 1. 主題來源檔

| 檔案 | 範圍 | 約略筆數 | 對應研究文件 |
|---|---|---|---|
| [`research/sources/linkedin.md`](../../research/sources/linkedin.md) | LinkedIn API（learn.microsoft.com）、Help、Legal、Premium 價格頁 | ~51 | LINKEDIN_API_FEASIBILITY、LINKEDIN_FREE_PREMIUM_COMPARISON、LINKEDIN_PREMIUM_FEATURE_MATRIX、NETWORKING_RESEARCH |
| [`research/sources/jobs.md`](../../research/sources/jobs.md) | ATS 公開 API（含實測）、聚合平台、技能分類、簽證擔保資料、公司資料 API | ~43 | JOB_SOURCE_EVALUATION、JOB_MATCHING_RESEARCH |
| [`research/sources/market_content.md`](../../research/sources/market_content.md) | 商業產品官網/價格頁、RSS/Atom 實測、LinkedIn 格式說明 | ~69 | MARKET_RESEARCH、COMPETITOR_ANALYSIS、CONTENT_AUTOMATION_RESEARCH |
| [`research/sources/oss_resume_interview.md`](../../research/sources/oss_resume_interview.md) | GitHub repos（gh api）、PyPI、ATS 解析說明、Google API 政策、證照頁 | ~90 | OPEN_SOURCE_EVALUATION、RESUME_GENERATION_RESEARCH、INTERVIEW_ASSISTANT_RESEARCH、LEARNING_INTELLIGENCE_RESEARCH |
| [`research/sources/ai_cost_image.md`](../../research/sources/ai_cost_image.md) | LLM/搜尋/圖片 API 價格與條款、框架文件、PyPI 發佈紀錄 | ~72 | AI_WORKFLOW_EVALUATION、IMAGE_GENERATION_RESEARCH、COST_ANALYSIS |
| [`research/sources/security.md`](../../research/sources/security.md) | 平台條款、個資法、OWASP、provider 資料政策、Windows 秘密管理 | ~50 | SECURITY_COMPLIANCE_RESEARCH |
| **合計** | | **~375** | |

## 2. 實測證據（非文件陳述）

| 檔案 | 內容 |
|---|---|
| `research/benchmarks/job_source_probe.md` | ~150 次公開職缺 API 探測：HTTP 狀態、筆數、延遲、欄位 |
| `research/evidence/job_sources/*.json` | 17 個 ATS/平台的截斷樣本（≤5 筆、描述截斷） |
| `research/benchmarks/feed_probe.md` | ~60 個 RSS/Atom/API 端點實測（41 個可用） |
| `research/benchmarks/oss_install_probe.md` | RenderCV+Typst、python-docx、trafilatura、Word COM 在本機 Windows 的安裝/執行結果 |
| `research/benchmarks/visual_tooling_probe.md` | 本機 Graphviz/Java/Node/Docker 有無；Pillow/matplotlib 產圖實測 |
| `research/benchmarks/vector_search_probe.md` | sqlite-vec Windows wheel、FTS5 啟用確認、依賴數量 dry-run |
| `examples/poc_output/live_job_probe.json` | 本 session PoC 對 4 個真實 board 的抓取 + 評分結果 |

## 3. 來源類型與可信度順序

1. 官方文件 / 官方 API 文件（learn.microsoft.com/linkedin、developers.google.com、platform.claude.com…）
2. 官方 GitHub repo / release notes / PyPI metadata（以 `gh api` 取得）
3. 官方法律條款與 Help Center（linkedin.com/legal、linkedin.com/help）
4. 官方價格頁（標註查詢日期與地區）
5. 原始研究論文
6. **實測**（本專案的 probe 與 PoC）——對「API 是否可用、回應長什麼樣」比文件更強；對「是否被允許」不能取代條款
7. 可信技術社群 / 律師事務所分析 / 媒體報導（標記為 PARTIALLY VERIFIED 或 UNVERIFIED）

## 4. 驗證狀態定義

| 狀態 | 意義 |
|---|---|
| VERIFIED | 直接讀到官方來源原文，或本專案實測證實 |
| PARTIALLY VERIFIED | 官方來源只支持部分主張，或只有搜尋摘要/二手來源 |
| UNVERIFIED | 只有第三方說法，或來自先前知識未重新查證 |
| UNKNOWN | 查不到或頁面無法讀取（例如 JS 渲染、403） |

## 5. 已知無法自動讀取、需人工以瀏覽器確認的來源

Teal / Jobscan / Simplify+ / Typefully / Shield / Kleo 價格頁；MongoDB 認證考試價格頁（JS 渲染）；Reddit API 條款；ESCO 授權頁（404）；DOL LCA 下載頁（403）；Gemini 免費層實際配額（僅 AI Studio 可見）；LinkedIn 台幣價格（需登入結帳頁）。
