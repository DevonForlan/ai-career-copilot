# Job Source Evaluation（Module B 職缺來源 + 公司情報）

- 研究日期：2026-12-06
- 範圍：海外職缺來源（ATS 公開 feed、聚合站、官方 API）、公司情報與簽證 sponsor 合法資料源
- 驗證狀態定義：`VERIFIED`（本次實測或官方文件原文確認）、`PARTIALLY VERIFIED`（部分實測，或只有文件、沒有實測）、`UNVERIFIED`（依既有知識，本次未確認）、`UNKNOWN`
- 實測紀錄：[`research/benchmarks/job_source_probe.md`](../../research/benchmarks/job_source_probe.md)；證據樣本：`research/evidence/job_sources/`；來源清單：[`research/sources/jobs.md`](../../research/sources/jobs.md)
- **所有實測結果都是真實 HTTP 呼叫，不是 mock**。

## 0. 結論摘要（TL;DR）

| 優先序 | 來源 | 建議 | 理由 |
|---|---|---|---|
| 1 | Greenhouse Job Board API | **ADOPT** | 免 key，實測 30 家目標公司 200，含完整 HTML JD；`pay_transparency=true` 可拿到結構化薪資 |
| 1 | Ashby Posting API | **ADOPT** | 免 key，16 家 200；有 `isRemote`、`workplaceType`、結構化 `compensation`（視雇主揭露而定） |
| 1 | Lever Postings API | **ADOPT** | 免 key，有 `workplaceType`、`country`、部分 `salaryRange`；目標公司命中較少 |
| 2 | Workable / SmartRecruiters / Recruitee / Personio 公開 feed | **INTEGRATE**（按需） | 實測可用，但目標公司中使用者少；做成同一個 provider interface 下的小 adapter |
| 2 | HN "Who is hiring"（Algolia HN API） | **INTEGRATE** | 免 key，每月一串，含大量 remote/visa 字樣；需要 LLM 結構化抽取 |
| 2 | Himalayas API | **INTEGRATE** | 免 key，12 萬筆 remote 職缺，有結構化薪資、時區限制 |
| 3 | Adzuna API | **INTEGRATE（選用）** | 需免費 key；涵蓋 SG/NL/DE/GB/CA/AU/US 等國的一般市場職缺 |
| 3 | Remotive / Jobicy / Arbeitnow / WWR RSS | **ADAPT**（低頻、僅個人使用、保留出處連結） | 可用，但資料量小或搜尋品質差，各有 attribution 條款 |
| — | RemoteOK | **REFERENCE** | 實測 tag 查詢回 0 筆；ToS 要求公開回連，個人工具不適用 |
| — | Workday `cxs` 端點 | **REJECT（自動化）/ REFERENCE（手動）** | 未公開文件、未授權給第三方；不實測 |
| — | LinkedIn / Indeed / Glassdoor 爬蟲、JobSpy | **REJECT** | 違反 ToS 與本專案 hard rule |
| — | LinkedIn Job Posting API、Indeed Publisher API、Google Cloud Talent Solution | **REJECT** | 給 ATS 合作夥伴或雇主用，不是求職者資料源；Indeed Publisher 已停止 |
| — | USAJobs | **REJECT** | 美國聯邦職缺，多要求美國公民身分，與目標無關 |

設計結論：**以「公司 watchlist + ATS 公開 feed」為主軸**（`examples/companies.example.yaml` 已有 49 個驗證過的 token），聚合站做補充探索。每家公司每 24 小時抓一次，請求依序送出，失敗就退避。

---

## 1. ATS 公開 Job Board API

### 1.1 Greenhouse Job Board API — ADOPT

| 項目 | 內容 | 狀態 |
|---|---|---|
| Endpoint | `GET https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true`；單筆 `GET .../jobs/{id}?pay_transparency=true&questions=false`；看名稱 `GET .../boards/{token}` | VERIFIED（實測） |
| Key | GET 不需要。文件原文："Only the application submission endpoint (POST ...) requires Basic Auth." | VERIFIED（[文件](https://developer.greenhouse.io/job-board.html)） |
| Rate limit | 文件只寫 "Requests may be rate limited for security and traffic reasons."，沒有數字 | VERIFIED（文件） |
| 使用條款 | 這支 API 的設計用途是讓雇主做自家職缺頁，文件沒有對第三方讀取的明確授權或禁止條款。資料是公開職缺。個人、低頻、非商業、不轉載的風險低 | PARTIALLY VERIFIED |
| 成本 | 免費 | VERIFIED |
| 更新頻率 | 即時反映雇主的 board（`updated_at`、`first_published` 欄位） | VERIFIED（欄位存在） |
| 覆蓋 | 實測 30 家目標公司 200（MongoDB 432、Databricks 846、Elastic 366、Datadog 392…） | VERIFIED |
| 資料完整度 | `title`、`location.name`（自由字串）、`content`（HTML entity escape 過的 HTML）、`departments`、`offices`、`metadata[]`（各公司自訂，如 Elastic 的 "Target Remote Countries"）、`first_published`、`updated_at`、`language`。**沒有 remote 旗標**；**列表沒有薪資**，單筆加 `pay_transparency=true` 才有 `pay_input_ranges`（MongoDB SF 職缺：USD 118,000–231,000） | VERIFIED |
| 整合可行性 | 非常高。一家公司一次 GET，含內容約 5–7 MB、0.5–0.8 s。建議每日一次，用 `updated_at` 做增量 diff | VERIFIED |
| 注意 | token 可能撞名：`wise` 是 "Wise Worksite Field Sales"，不是 Wise 金融。務必用 `/boards/{token}` 的 `name` 驗證。不存在的 board 回 404 | VERIFIED |

### 1.2 Lever Postings API — ADOPT

| 項目 | 內容 | 狀態 |
|---|---|---|
| Endpoint | `GET https://api.lever.co/v0/postings/{site}?mode=json`；支援 `skip`、`limit`、篩選參數；EU instance 用 `api.eu.lever.co` | VERIFIED（實測 + [README](https://github.com/lever/postings-api)） |
| Key | GET 不需要 | VERIFIED |
| Rate limit | README 沒寫明確數字 | UNVERIFIED |
| 使用條款 | 用途同樣是給雇主做職缺頁；公開資料，個人低頻使用 | PARTIALLY VERIFIED |
| 覆蓋 | 目標公司命中少：Palantir 302、Spotify 110；Mistral、Atlassian、Canva、Couchbase 都 404 | VERIFIED |
| 資料完整度 | `text`（標題）、`categories{commitment,department,location,team,allLocations}`、`country`（ISO2）、**`workplaceType`**（hybrid/remote/onsite）、`createdAt`、`descriptionPlain`、`lists[]`（需求條列）、`additionalPlain`、**`salaryRange`**（部分職缺才有，Spotify board 出現過） | VERIFIED |
| 延遲 | 1.5–2.2 s；404 有時要 7 s | VERIFIED |

### 1.3 Ashby Public Job Posting API — ADOPT

| 項目 | 內容 | 狀態 |
|---|---|---|
| Endpoint | `GET https://api.ashbyhq.com/posting-api/job-board/{JOB_BOARD_NAME}?includeCompensation=true` | VERIFIED（實測 + [文件](https://developers.ashbyhq.com/docs/public-job-posting-api)） |
| Key | 不需要 | VERIFIED |
| Rate limit | 文件沒寫 | UNKNOWN |
| 使用條款 | 文件寫明用途是 "If you host your own careers page, you can use this data to populate it"。第三方讀取公開資料屬灰色但低風險 | PARTIALLY VERIFIED |
| 覆蓋 | 16 家 200：OpenAI 884、Snowflake 399、ClickHouse 215、Cohere 113、Kong 120、Supabase 83、Redis 28… | VERIFIED |
| 資料完整度 | `title, location, secondaryLocations[], address, department, team, employmentType, **isRemote**, **workplaceType**, publishedAt, isListed, descriptionHtml, descriptionPlain, jobUrl, applyUrl, **compensation**{compensationTierSummary, compensationTiers[]...}, shouldDisplayCompensationOnJobPostings` | VERIFIED |
| 注意 | 薪資揭露看雇主：Snowflake 有（"$160K – $230K"、"A$117K – A$167.9K"），ClickHouse、Redis 是空的。**同一職缺可能出現多筆**（ClickHouse 同一標題連續 5 筆），要做 board 內去重。不存在的 board 回 404，但 `confluent` 回 200 / 0 筆（board 存在但空） | VERIFIED |

### 1.4 SmartRecruiters Posting API — INTEGRATE（按需）

- Endpoint：`GET https://api.smartrecruiters.com/v1/companies/{companyIdentifier}/postings?limit=&offset=&q=`。實測 BoschGroup 200，`totalFound` 5130；加 `q=data engineer` 剩 2388（篩選很鬆）。VERIFIED
- 欄位：`name, location{city,country,remote,hybrid,fullLocation}, experienceLevel, typeOfEmployment, industry, function, department, releasedDate, refNumber, customField`。列表**沒有 JD 全文**，要再打單筆 posting 端點（UNVERIFIED，未實測）。
- **陷阱：不存在的公司也回 200 + `totalFound: 0`**（實測 `Visa`），沒辦法用來驗證 token。VERIFIED
- 文件頁有 Rate Limiting 章節，但本次沒抓到具體數字。PARTIALLY VERIFIED（[文件](https://developers.smartrecruiters.com/docs/posting-api)）
- 目標公司中使用者少，等 watchlist 裡真的有需要的公司再接。

### 1.5 Workable — INTEGRATE（按需）

- `GET https://apply.workable.com/api/v1/widget/accounts/{subdomain}`（輕量）與 `GET https://www.workable.com/api/accounts/{subdomain}?details=true`（含 description）都實測 200（Hugging Face，9 筆）。VERIFIED
- 欄位：`title, shortcode, employment_type, telecommuting, department, country, city, locations[], experience, function, industry, education, description, published_on, created_at, application_url`
- 這是 widget 用的公開端點，非正式 developer API（正式 API 要雇主 token）。PARTIALLY VERIFIED

### 1.6 Recruitee — INTEGRATE（按需）

- `GET https://{company}.recruitee.com/api/offers/`，實測 bunq 200，16 筆、447 KB、3.5 s。VERIFIED
- 欄位豐富：**`salary{min,max,period,currency}`**、`remote/hybrid/on_site`、`experience_code`、`education_code`、`requirements`、`description`、`tags`、`close_at`。VERIFIED
- 荷蘭/歐洲新創使用者多，對 NL 求職有用。

### 1.7 Personio — INTEGRATE（按需）

- `GET https://{company}.jobs.personio.de/xml` 回 XML（`<workzag-jobs><position>`），實測 200。欄位：`subcompany, office, additionalOffices, department, name, jobDescriptions, employmentType, seniority, schedule, yearsOfExperience, occupation`。VERIFIED
- 實測樣本含測試職缺（`[Sharin - Test]`），需要過濾。德國中小企業多。

### 1.8 Teamtailor — REFERENCE

- 官方 API 需要公司發的 API key，求職者拿不到。公開職缺頁可能有 RSS，但本次未驗證。UNVERIFIED

### 1.9 Workday — 自動化 REJECT / 手動 REFERENCE

- Workday **沒有給求職者或第三方的公開職缺 API**。職缺頁背後的 `https://{tenant}.wd{N}.myworkdayjobs.com/wday/cxs/{tenant}/{site}/jobs`（POST JSON）是前端內部端點，沒有文件、沒有授權條款。社群爬蟲（含 JobSpy 類工具）會用它。UNVERIFIED（依既有知識，**本次刻意不實測**）
- 風險評估：這不是 LinkedIn 等級的明文禁止，但屬於「使用未公開內部 API」：
  1. 每個客戶的 careers site 適用該公司自己的網站條款，多數禁止自動化擷取；
  2. 端點隨時可能改版或加 bot 防護；
  3. 大公司（很多 APAC 大廠、銀行）用 Workday，覆蓋缺口真實存在。
- 建議：V1 不做自動抓取。改用：(a) 公司 careers 頁的官方 job alert email（使用者手動訂閱，之後由 email 匯入模組解析）；(b) watchlist 中標記 `ats: workday` 提醒手動查看。若之後要開，需要使用者明確決定，並記錄到 DECISION_LOG。

---

## 2. 聚合站 / 官方職缺 API

### 2.1 Adzuna API — INTEGRATE（選用）

- 需要註冊拿 `app_id` + `app_key`（免費）。文件原文："Register to receive an app_key and app_id"。VERIFIED（[overview](https://developer.adzuna.com/overview)）
- 端點形如 `GET https://api.adzuna.com/v1/api/jobs/{country}/search/{page}?app_id=&app_key=&what=&where=`；涵蓋國家包含 gb, us, ca, au, de, nl, sg 等，**不含日本**。UNVERIFIED（沒有 key，未實測）
- 欄位據知有 `salary_min/max`、`salary_is_predicted`、`contract_type`、`category`；description 是截斷片段，不是全文。UNVERIFIED
- 條款：據知要求顯示 Adzuna attribution，並有每日呼叫上限（免費層）。UNVERIFIED，接之前要讀 Terms 原文
- 價值：補「非科技公司、在地市場」職缺（如新加坡、荷蘭在地企業）。JD 片段不夠做精準 match，只能當 lead，再導回原頁。

### 2.2 Himalayas — INTEGRATE

- `GET https://himalayas.app/jobs/api`，免 key，實測 200，`totalCount` 122,681；cursor 分頁（`nextCursor`，offset 已 deprecated）。VERIFIED
- 文件原文："No API key is required... With a key, your account gets its own allowance of 60 requests per minute and 10,000 per day"。VERIFIED（[文件](https://himalayas.app/api)）
- 欄位：`title, companyName, companySlug, employmentType, minSalary, maxSalary, currency, salaryPeriod, seniority[], locationRestrictions[], timezoneRestrictions[], categories, description, pubDate, expiryDate, applicationLink`。**`locationRestrictions`、`timezoneRestrictions` 對台灣（UTC+8）求職者直接有用**。VERIFIED
- 條款細節（attribution、商用）本次沒讀到全文。PARTIALLY VERIFIED

### 2.3 HN "Ask HN: Who is hiring?"（Algolia HN Search API）— INTEGRATE

- 找每月串：`GET https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring`，實測最新為 "Ask HN: Who is hiring? (December 2026)"，id 50716606，281 則留言。VERIFIED
- 串內搜尋：`GET https://hn.algolia.com/api/v1/search?tags=comment,story_{id}&query=MongoDB`，實測 200。全串可用 `GET /api/v1/items/{id}`（UNVERIFIED，未實測，回應會很大）。
- 免 key；Algolia HN API 沒有正式 SLA 或條款頁。PARTIALLY VERIFIED
- 留言是自由文字（慣例 `Company | Role | Location | REMOTE | VISA`），要用規則加 LLM 抽取（見 JOB_MATCHING_RESEARCH §2），並把留言當不可信輸入。很多貼文直接寫 "VISA" 或 "Visa sponsorship available"，對簽證分類器是高價值訊號。

### 2.4 Remotive — ADAPT（低頻）

- `GET https://remotive.com/api/remote-jobs?category=&search=&limit=`，實測 200。VERIFIED
- 回應內含 legal notice：要回連 Remotive 並標示來源、**禁止轉送到第三方站**（Jooble、Google Jobs、LinkedIn…）、**職缺延遲 24 小時**。VERIFIED（payload 原文）
- 搜尋品質差（`search=data engineer` 第一筆是 copywriter）。適合每日一次抓 software-dev 類，自己在本地篩選。

### 2.5 RemoteOK — REFERENCE

- `GET https://remoteok.com/api?tag=database` 回 200，但只有 legal notice 物件、0 筆職缺。原因不明（可能 tag 名稱或 UA 篩選）。PARTIALLY VERIFIED
- ToS（payload 原文）：要求 dofollow 回連並標示 Remote OK，否則停權。個人本機工具沒有公開頁面可以回連，嚴格說無法滿足條款，所以不整合。

### 2.6 We Work Remotely RSS — ADAPT

- `https://weworkremotely.com/categories/remote-back-end-programming-jobs.rss` 實測 200，33 筆；RSS 2.0 加自訂 `<region>`、`<country>`、`<skills>`、`<category>`；`ttl` 60。VERIFIED
- RSS 本來就是給訂閱用的，個人閱讀風險最低。內容只有摘要，申請時導回原站。

### 2.7 Arbeitnow — ADAPT

- `GET https://www.arbeitnow.com/api/job-board-api`，實測 200，每頁 300 筆、2.1 MB。VERIFIED
- 條款（payload 原文）："free public API for jobs, please do not abuse... For commercial use, please get in touch"；每小時更新。以德國/歐洲職缺為主，含 `remote` 旗標、`tags`、`job_types`。VERIFIED

### 2.8 Jobicy — ADAPT

- `GET https://jobicy.com/api/v2/remote-jobs?count=&tag=`，實測 200，但回應提示這是 legacy endpoint，要求遷移到 `https://jobicy.com/api/jobs`。VERIFIED
- 條款（payload 原文）：要清楚標示 Jobicy 並附連結，申請按鈕導向原 URL。欄位含 `salaryMin/Max/Currency/Period`、`jobLevel`、`jobGeo`。實作時直接用新端點（未實測）。

### 2.9 USAJobs — REJECT

- 需要 API key（Authorization-Key + 註冊 email）。只有美國聯邦政府職缺，多數要求美國公民身分，與目標無關。開發者站實測回 400（可能擋 UA）。PARTIALLY VERIFIED

### 2.10 JobSpy 類爬蟲 — REJECT

- [speedyapply/JobSpy](https://github.com/speedyapply/JobSpy)（MIT，約 5k stars，2026-11 仍有更新）：爬 LinkedIn、Indeed、ZipRecruiter、Glassdoor、Google Jobs、SEEK、Naukri 等。VERIFIED（repo 結構）
- 直接違反本專案 hard rule（禁止爬 LinkedIn），也違反 Indeed、Glassdoor 的 ToS。**不引入套件、不呼叫**。
- 可參考的部分：`jobspy/model.py` 的 `JobPost` / `Compensation(interval, min_amount, max_amount, currency)` / `Location` 正規化 schema 設計（MIT 授權，可以參考概念，不複製爬蟲碼）。

### 2.11 LinkedIn Job Posting API — REJECT

- LinkedIn 的 Job Posting API 屬於 Talent Solutions 合作計畫，給 ATS 或招募平台**把職缺發到 LinkedIn**，不是讓求職者搜尋。需要合作夥伴審核。UNVERIFIED（依既有知識，本次未打開官方頁）
- 求職者能合規用的只有：手動瀏覽、LinkedIn job alert email（使用者自己訂閱，之後交給 email 解析模組）、官方 data export（含自己的申請紀錄）。

### 2.12 Indeed Publisher / Job Search API — REJECT

- Indeed Publisher Program（舊的 job search API）已停止接受新 publisher，現在只剩給雇主或 ATS 的 API。UNVERIFIED（依既有知識）
- Indeed 網站禁止爬取。

### 2.13 Google Cloud Talent Solution — REJECT（不是資料源）

- 是給雇主或職缺網站對**自己的職缺庫**做搜尋與比對的服務，不提供職缺資料。UNVERIFIED（依既有知識）。可以參考它的職缺 schema 或 job category 分類概念。

---

## 3. 建議的 Provider 介面（對應 `src/copilot/providers/`）

```
JobSourceProvider
  name: str                      # "greenhouse" | "lever" | "ashby" | "workable" | ...
  fetch(company_cfg) -> list[RawPosting]     # 一次一家公司
  normalize(raw) -> Posting                  # 統一 schema
MockJobSourceProvider            # 讀 tests/fixtures/jobs_*_sample.json，測試不碰網路
```

統一 `Posting` 最低欄位（從實測欄位對映）：

| 統一欄位 | Greenhouse | Lever | Ashby |
|---|---|---|---|
| source_job_id | `id` | `id` | `id` |
| title | `title` | `text` | `title` |
| company | config / `company_name` | config | config |
| locations[] | `location.name`（要拆 `;`）+ `offices[].name` | `categories.allLocations` | `location` + `secondaryLocations[].location` |
| country | 解析 location | `country` | `address.postalAddress.addressCountry` |
| workplace_type | 無 → 從 JD 抽取，不確定就 `UNKNOWN` | `workplaceType` | `workplaceType` / `isRemote` |
| salary | 單筆 `pay_input_ranges`（cents） | `salaryRange` | `compensation.compensationTiers` |
| description_html / text | `content`（先 html.unescape） | `description` / `descriptionPlain` + `lists` | `descriptionHtml` / `descriptionPlain` |
| posted_at | `first_published` | `createdAt`（epoch ms） | `publishedAt` |
| updated_at | `updated_at` | — | — |
| url | `absolute_url` | `hostedUrl` | `jobUrl` |

抓取政策：依序抓、每家間隔 ≥1 s、每日一次、HTTP 429/5xx 指數退避、存 raw JSON 以便重跑 normalize、User-Agent 用通用字串，不帶個資。JD 一律當不可信資料，只抽取、不執行。

---

## 4. Company Intelligence（公司情報與簽證 sponsor 合法資料源）

### 4.1 公司基本與動態

| 來源 | 存取方式 | Key / 成本 | 實測 | 建議 | 狀態 |
|---|---|---|---|---|---|
| 官方網站、engineering blog | RSS（多數 blog 有 `/feed` 或 `/rss`）或手動 | 免費 | 未實測 | ADOPT（RSS 優先） | UNVERIFIED |
| SEC EDGAR（美國上市公司） | `https://data.sec.gov/submissions/CIK##########.json`、`/api/xbrl/companyfacts/CIK##########.json` | 免費、免 key | `CIK0001441816` → 200，`MongoDB, Inc.`，最近 forms `4, 144, 10-Q, 8-K` | ADOPT（10-K 的 headcount、地區營收、風險因子；8-K 的裁員或併購） | VERIFIED（data.sec.gov） |
| SEC 存取政策 | SEC 要求 declared User-Agent（含聯絡方式），上限 10 req/s | — | `www.sec.gov` 對通用 UA 回 **403 "Request Rate Threshold Exceeded"**；`data.sec.gov` 則接受 | 本專案不能把使用者 email 放進 UA。做法：在 `private/` config 讓使用者自行決定 UA 字串，預設只打 data.sec.gov | PARTIALLY VERIFIED |
| GitHub org API | `https://api.github.com/orgs/{org}`、`/orgs/{org}/repos` | 未認證 60 req/h（實測 header），token 可到 5000/h | `mongodb` → 200，313 public repos | ADOPT（技術棧、開源活躍度） | VERIFIED |
| Wikidata | `wbsearchentities` / `wbgetentities`，SPARQL `query.wikidata.org` | 免費，CC0 | `MongoDB Inc.` → Q4546965 | ADOPT（總部、成立年、員工數、ticker、官網） | VERIFIED |
| Wikipedia REST | `https://en.wikipedia.org/api/rest_v1/page/summary/{title}` | 免費，CC BY-SA | 未實測 | ADOPT（摘要，需標示出處） | UNVERIFIED |
| 新聞 RSS | Google News RSS（`news.google.com/rss/search?q=`）、公司 newsroom RSS | 免費 | 未實測 | ADAPT（Google News RSS 條款模糊，只用於個人閱讀） | UNVERIFIED |
| Crunchbase API | Basic/Enterprise API 需付費授權；免費層功能有限 | 付費（價格要談，常見年費數千美元以上，**價格未查證，2026-12-06**） | 未實測 | REJECT（成本不符個人工具），改用 Wikidata、SEC、新聞 | UNVERIFIED |
| Glassdoor | 公開 API 已關閉多年，網站禁止爬取 | — | 不實測 | REJECT（使用者手動閱讀，筆記存 KB） | UNVERIFIED |
| Levels.fyi | 沒有公開 API；網站資料有版權 | — | 不實測 | REFERENCE（手動查詢） | UNVERIFIED |

### 4.2 簽證 sponsor 合法資料源（強訊號）

這些是**政府公開的法定名冊或揭露資料**。它們代表「這家公司（法人）具備 sponsor 資格或有 sponsor 紀錄」，**不等於某個職缺提供 sponsorship**。在分類器裡它們是公司層級的佐證，不能把職缺層級的狀態改成 `CONFIRMED_AVAILABLE`（見 JOB_MATCHING_RESEARCH §5）。

| 來源 | URL / 格式 | 實測 | 用法 | 狀態 |
|---|---|---|---|---|
| **UK Home Office – Register of licensed sponsors: workers** | 頁面 `https://www.gov.uk/government/publications/register-of-licensed-sponsors-workers`；用 GOV.UK Content API `https://www.gov.uk/api/content/government/publications/register-of-licensed-sponsors-workers` 取得當日附件 URL | 200；2026-12-04 更新；CSV `SP_-_Worker_and_Temporary_Worker_Web_Register_-_2026-12-04.csv`，10.9 MB，`text/csv` | 每週下載一次，比對公司法人名稱（欄位據知含 Organisation Name、Town/City、County、Type & Rating、Route，如 "Skilled Worker"）。**CSV 檔名與 media id 每次更新都會變**，必須透過 Content API 解析 | VERIFIED（URL、格式）；欄位名 UNVERIFIED（未下載全檔） |
| **Netherlands IND – Public register recognised sponsors（labour & highly skilled migrants）** | `https://ind.nl/en/public-register-recognised-sponsors/public-register-regular-labour-and-highly-skilled-migrants` | 200（curl）；頁內 HTML 表格約 13k 列、976 KB，**沒有 CSV 下載連結**；含 "MongoDB Netherlands B.V." | 解析 HTML 表格（組織名稱、KvK 號碼）。Python `urllib` 遇到 SSL 憑證鏈錯誤，要用 `truststore` 或 `certifi`。對荷蘭 HSM（kennismigrant）簽證，「recognised sponsor」是**法定前提**，是很強的訊號 | VERIFIED |
| **US DOL OFLC – LCA (H-1B) disclosure data** | `https://www.dol.gov/agencies/eta/foreign-labor/performance`（季度 xlsx） | **403**（非瀏覽器 UA 被擋） | 每季手動下載 xlsx 放進 `data/`，再匯入 SQLite（雇主、職稱、SOC、worksite、wage）。很適合薪資行情分析 | UNVERIFIED（本次被擋） |
| **USCIS H-1B Employer Data Hub** | `https://www.uscis.gov/tools/reports-and-studies/h-1b-employer-data-hub` | 200（頁面） | 雇主層級 approvals/denials（據知可下載 CSV） | PARTIALLY VERIFIED |
| 其他國家 | 德國沒有公開 sponsor 名冊（Blue Card 不需要雇主預先認證）；新加坡 MOM 沒有公開 EP 雇主名冊；日本、加拿大、澳洲沒有對等的公開清單（加拿大 LMIA 正面雇主清單據知在 open.canada.ca） | 未實測 | 只能靠職缺文字 | UNVERIFIED |

**法人名稱比對**：名冊上是法人（如 "MongoDB Netherlands B.V."、"MongoDB Limited"），職缺上是品牌名。做法：正規化（去掉 B.V./Ltd/Inc/GmbH/Limited/LLC、標點、大小寫），先精確再模糊（token set ratio ≥ 90），每個 watchlist 公司在 config 手動確認對應的法人名（`sponsor_entities: [...]`）。不自動當成事實。

---

## 5. 風險與待辦

1. **ATS 條款灰色地帶**：Greenhouse、Lever、Ashby 的公開 API 設計給雇主用。個人、低頻、非商業、不轉載可以接受，但若專案公開成作品集，README 要寫明用途並附來源；不要公開散布抓到的職缺資料庫。
2. **覆蓋缺口**：Workday（大型企業、APAC 銀行、日本大廠）與自建 ATS 無法自動化；新加坡、日本在地職缺覆蓋弱。用 email alert 匯入補。
3. **Token 漂移**：公司會換 ATS（Confluent、Mercari 的 board 存在但為 0 筆）。每週對 watchlist 做 health check，連續 0 筆就標記 `stale`。
4. **SmartRecruiters 0 筆歧義**、**Ashby board 內重複**、**Personio 測試職缺**：normalize 階段處理。
5. **未驗證項**：Adzuna 條款與覆蓋國、Teamtailor、DOL LCA 下載、UK CSV 欄位名、Crunchbase 價格。實作前要補驗。
