# Resume 產生研究（Resume Generation Research）

- 研究日期：2026-12-06
- 相關文件：[`OPEN_SOURCE_EVALUATION.md`](OPEN_SOURCE_EVALUATION.md)、[`research/benchmarks/oss_install_probe.md`](../../research/benchmarks/oss_install_probe.md)、[`research/sources/oss_resume_interview.md`](../../research/sources/oss_resume_interview.md)
- 狀態標記：VERIFIED、PARTIALLY VERIFIED、UNVERIFIED、UNKNOWN

## TL;DR（建議）

1. **Source of truth 是自有的 master resume 資料模型（SQLite）**，每一條 bullet 都連回一筆 `verified` 的 experience 或 evidence 紀錄。JSON Resume 與 RenderCV YAML 都只是「匯出格式」。
2. **Windows 的 PDF pipeline**：master → RenderCV YAML → `rendercv render`（Typst）→ PDF。純 pip 安裝，本機實測成功。在 cp950 主控台下必須設定 `PYTHONUTF8=1`。
3. **DOCX**：用 python-docx 從同一份資料直接產生（單欄、Word 內建 Heading 樣式、不用表格與文字方塊）。DOCX→PDF 不是必要步驟；真的需要時，在互動式工作階段用 Word COM。
4. **每份產出都附 truthfulness report**（bullet ↔ 來源紀錄 ↔ 驗證狀態），並在 PDF 產生後做 round-trip 抽字檢查。
5. Keyword 對齊只能「改寫既有事實的措辭」或「加入使用者 attest 過的 skill」，絕不堆砌 keyword。
6. Gmail 與 Calendar：personal OAuth app 只有自己一個使用者時，可以不經 Google verification。但 External + Testing 狀態的 refresh token **7 天就會過期**（VERIFIED）。tracker 的 Gmail 整合應列為可選功能，並優先採用「使用者手動轉寄或貼上」。

---

## 1. Master resume 資料模型

### 1.1 現有格式比較

| 面向 | JSON Resume | RenderCV YAML | 自訂（建議） |
|---|---|---|---|
| 定位 | 交換標準（basics、work、education、skills、projects…） | 渲染輸入（`cv.sections` 任意標題 + 9 種 entry type + `design`） | 知識庫 + 渲染來源 |
| 每條 bullet 的證據 | 無 | 無 | `evidence_ids`、`verification_status` |
| 可見性（公開／私密／機密） | 無 | 無 | `visibility: public / private / confidential` |
| 多版本與 tailoring | 無（每份就是一份檔案） | 無 | `resume_versions` + `version_items` |
| 生態 | 多 theme；Reactive Resume 可匯入 | 9 個 Typst theme、JSON Schema 自動完成 | 匯出到兩者 |
| 狀態 | 舊 repo 已 archived，搬到 `jsonresume/jsonresume.org` monorepo（VERIFIED） | v2.8，活躍（VERIFIED） | — |

### 1.2 建議 schema（SQLite，手寫 SQL）

```sql
-- 事實層：只有 verified 的才能進 resume
CREATE TABLE experiences (
  id INTEGER PRIMARY KEY,
  kind TEXT CHECK (kind IN ('job','project','education','cert','talk','oss')),
  org_public_name TEXT,          -- 對外可用的雇主名稱（可為 "A Taiwan fintech company"）
  title TEXT, start_date TEXT, end_date TEXT, location TEXT,
  visibility TEXT CHECK (visibility IN ('public','private','confidential')) DEFAULT 'private'
);
CREATE TABLE achievements (       -- 一條「可被寫成 bullet 的事實」
  id INTEGER PRIMARY KEY,
  experience_id INTEGER REFERENCES experiences(id),
  fact TEXT NOT NULL,             -- 中性事實敘述，不是行銷文案
  metric_value TEXT, metric_unit TEXT, metric_basis TEXT,   -- 例如 "p95 latency"、"measured in prod APM"
  skills_json TEXT,               -- ["MongoDB","Kafka"]
  verification_status TEXT CHECK (verification_status IN ('verified','self_reported','unverified')) NOT NULL,
  visibility TEXT CHECK (visibility IN ('public','private','confidential')) NOT NULL,
  verified_at TEXT
);
CREATE TABLE evidence (           -- 佐證：commit、證照、績效紀錄、公開文章（confidential 只存描述，不存內容）
  id INTEGER PRIMARY KEY, achievement_id INTEGER REFERENCES achievements(id),
  kind TEXT, locator TEXT, note TEXT
);
CREATE TABLE skill_attestations ( -- 使用者明確確認「我有這個 skill」（對應 Resume Matcher 的 attested 概念）
  skill TEXT PRIMARY KEY, level TEXT, attested_at TEXT NOT NULL, evidence_note TEXT
);
-- 產出層
CREATE TABLE resume_versions (
  id INTEGER PRIMARY KEY, job_id INTEGER, base_version_id INTEGER,
  created_at TEXT, renderer TEXT, theme TEXT, output_pdf TEXT, output_docx TEXT,
  approved_at TEXT                 -- 人工核准後才能附在投遞上
);
CREATE TABLE resume_bullets (
  id INTEGER PRIMARY KEY, version_id INTEGER REFERENCES resume_versions(id),
  section TEXT, ord INTEGER, text TEXT NOT NULL,
  achievement_id INTEGER NOT NULL REFERENCES achievements(id),  -- 每條 bullet 必須有來源
  rewrite_kind TEXT CHECK (rewrite_kind IN ('verbatim','rephrased','keyword_aligned'))
);
```

設計原則：
- `achievement_id NOT NULL` 從 schema 層面保證「沒有來源的 bullet 不能存在」。
- `confidential` 的 achievement 在送進外部 LLM 前會被過濾，或改用人工撰寫的匿名版本（另建一筆 `visibility='private'` 的 achievement）。
- 匯出器：`export_rendercv_yaml(version_id)`、`export_jsonresume(version_id)`。匯出時剝除 evidence 與 visibility 欄位。

---

## 2. ATS 友善度：事實與證據強度

大部分網路上的「ATS 規則」來自販售 resume 服務的廠商部落格，證據強度弱。下表區分 **一手（ATS 廠商自己的文件）**、**二手（廠商部落格）** 與 **本機實測**。

| 主張 | 證據 | 強度 | 狀態 |
|---|---|---|---|
| Greenhouse 接受 .doc、.docx、.pdf、.rtf、.txt 上傳 | Greenhouse Support「Supported formats for resumes, cover letters…」 | 一手 | PARTIALLY VERIFIED（搜尋摘要，頁面未全讀） |
| Greenhouse 無法 parse 超過 2.5MB 的 resume，圖片多的檔案容易超過 | Greenhouse Support「Unsuccessful resume parse」 | 一手 | PARTIALLY VERIFIED（搜尋摘要） |
| Greenhouse 的 parse 失敗原因包括資訊不足、非標準檔案類型、無法辨識的字元 | Greenhouse Support「Why didn't the candidate's resume import correctly?」 | 一手 | PARTIALLY VERIFIED |
| Lever parser 支援 .docx、PDF、RTF、HTML、ODF 等 | Lever Help「Understanding Resume Parsing」 | 一手 | PARTIALLY VERIFIED |
| 「Tables and columns will put words… on different lines」；建議 .doc/.docx；PDF 要從文書軟體匯出、不要用掃描；用標準 section 標題；避免 header/footer | Workable（本身是 ATS 廠商）部落格 | 一手廠商，但是部落格 | VERIFIED（已讀頁面） |
| Jobscan 建議避免 header/footer、圖形、表格、多欄 | Jobscan 部落格 | 二手（賣 ATS 掃描服務） | UNVERIFIED（只看到搜尋摘要） |
| 「PDF 比 DOCX 難 parse」 | 多個 resume 廠商部落格說法互相矛盾；有的稱 Greenhouse 處理文字型 PDF 沒問題 | 弱、矛盾 | UNVERIFIED |
| 文字型 PDF 可被可靠抽字，icon 字型會產生雜訊字元 | 本機實測：RenderCV PDF 用 pypdf 抽字，聯絡列有 5 個 PUA 字元；Word 匯出的 PDF 抽字與原文一致 | 本機實測 | VERIFIED |

**實務結論**（以一手與實測證據為主）：
- 單欄排版、標準 heading（Summary、Experience、Education、Skills、Certifications、Projects）、不放圖片與 icon、不把重要資訊放在 header/footer。
- 同時保留 **PDF**（給人看、版面穩定）與 **DOCX**（遇到明確要求 Word 的表單時用）。
- 檔案小於 2.5MB（Typst 產出約 75KB，沒有問題）。
- 自動檢查：pypdf round-trip，確認 heading、email、電話、每段雇主名稱都能被抽出，且 PUA 字元數為 0。

---

## 3. Keyword 對齊（不堆砌）

Resume Matcher 的做法（原始碼 VERIFIED）可以當作基準：
- ATS score 純程式碼計算，權重為 keyword 0.40、skills 0.20、title 0.15、section completeness 0.15、date consistency 0.10。
- 缺少的 keyword 分成兩類：「master 已有」與「master 沒有」。後者必須使用者 **attest** 才能加入，而且只能放進 skills/summary，外加最多兩行既有 bullet；替換後的句子必須保留原本所有事實，除了 keyword 之外不得新增內容。

我們的流程：
1. JD 解析：用 LLM 結構化抽出 `must_have`、`nice_to_have`、`title`、`seniority`（JD 視為 untrusted data），再用 RapidFuzz 加同義詞表正規化（例如 "Mongo" → "MongoDB"、"K8s" → "Kubernetes"）。
2. 比對：JD skill ↔ `achievements.skills_json` ∪ `skill_attestations`。
3. 選 bullet：以「覆蓋 must_have 的 verified achievements」排序，有字數或頁數限制（1 頁或 2 頁）。
4. 改寫：LLM 只能做 `rephrased` 或 `keyword_aligned` 改寫。產出後跑 deterministic 檢查：數字、專有名詞、年份必須出現在來源 achievement 中（參考 career-ops 的「numbers or facts appear in neither your CV…」檢查）。
5. 堆砌防護：同一 keyword 在全文出現超過 3 次就警告；禁止白字或隱藏文字；禁止在 Skills 列出沒有 attest 的 skill。

---

## 4. Resume parsing 函式庫現況

| 函式庫 | 狀態 | 結論 |
|---|---|---|
| pyresparser | 最後 release 2019-12-15、GPL-3.0、依賴舊 spaCy（VERIFIED） | 已停更，REJECT |
| resume-parser（PyPI） | 0.8.4（2021-12-26，VERIFIED） | 停更，REJECT |
| OpenResume parser | TS，AGPL，最後 push 2024-10（VERIFIED） | 只參考啟發式 |
| Resume Matcher `ats_parse/`（pdfminer） | 活躍，Apache-2.0（VERIFIED） | 可 ADAPT round-trip 檢查 |
| pypdf | 7.2.0，BSD，不需要 Poppler（實測） | ADOPT，用於 round-trip |

我們不需要「解析別人的履歷」。唯一需求是 **round-trip 自我檢查**，以及首次匯入既有履歷時一次性輔助抽取（LLM 加人工確認即可）。

---

## 5. PDF 產生選項（Windows）

| 選項 | 安裝 | 實測 | 品質與 ATS | 維運 | 結論 |
|---|---|---|---|---|---|
| **RenderCV → Typst** | `pip install "rendercv[full]"`（約 35 秒；wheel 已內含 Typst） | **成功**，render 約 2 秒 | 排版佳、文字層完整；需關閉 icon | 低 | **首選** |
| 自訂 Typst template + PyPI `typst` | `pip install typst` | 同上（編譯器相同） | 完全可控 | 中（要自己維護 template） | 第二階段可考慮（例如需要 ATS 最保守的單欄） |
| HTML/Jinja2 → Playwright Chromium `page.pdf()` | pip 加上下載 Chromium | 未測（Resume Matcher 與 career-ops 採用） | 好；可與 Web UI 預覽共用 template | 中（Chromium 更新） | 備案 |
| WeasyPrint | 需 MSYS2 + Pango，或 standalone exe（官方文件警告防毒誤判）（VERIFIED） | 未測 | 好 | **高（Windows DLL 問題）** | REJECT |
| ReportLab | pip | 未測 | 需手刻座標 | 高 | REJECT |
| LaTeX（MiKTeX） | 大型安裝；ai-job-search README 指出 pdflatex 在新版 MiKTeX 會遇到 fontawesome5 錯誤 | 未測 | 好 | 高 | REJECT |
| LibreOffice headless `soffice --convert-to pdf` | 約 350MB | 未測 | 中 | 中 | 備案 |
| DOCX → Word COM（直接用 COM 或 docx2pdf） | 需 Office；docx2pdf 最後 release 2021-12-11 | **COM 成功**，約 7.6 秒 | 與 DOCX 一致 | 中；非互動式排程可能失敗（UNVERIFIED） | 可選 |

**建議**：PDF 用 RenderCV/Typst 產生，DOCX 用 python-docx 產生，兩者都從同一份 master 資料直接產出，**不做格式間轉換**。

---

## 6. DOCX 產生

- **python-docx 1.2.0**（MIT）：實測 0.12 秒產生。使用 Word 內建 `Heading 1` 與 `List Bullet` 樣式，ATS 與螢幕閱讀器都能辨識結構。
- **docxtpl 0.20.2**（LGPL-2.1）：讓使用者在 Word 裡設計範本（Jinja2 標記），適合「保留某個特定的公司履歷格式」。以依賴形式使用 LGPL 沒有問題。
- 規則：單欄、不用表格排版、不用文字方塊、聯絡資訊放在本文第一段而不是 header、字型用 Calibri、Arial 或 Aptos 這類標準字型。

---

## 7. 版本控制與 diff

- `resume_versions.base_version_id` 形成樹狀結構（master → 各 JD 的 tailored 版本）。
- Diff：以 `resume_bullets` 為單位，用 `difflib.SequenceMatcher` 比對文字，並顯示 `achievement_id` 是否變更。在 UI 用 HTMX partial 顯示 side-by-side。
- 匯出的 YAML 與 Markdown（RenderCV 會同時產出 `.md`）可放在 `private/resumes/<version>/`，用 git 追蹤（`private/` 本身已 git-ignored，若要版控可另開私有 repo）。
- 投遞時記錄 `applications.resume_version_id` 與 PDF 的 SHA-256，確保日後能還原「當時送出的是哪一份」。

---

## 8. Truthfulness report

每次產出都生成 `truthfulness_report.json` 與一個 HTML 檢視頁：

| 欄位 | 內容 |
|---|---|
| bullet_text | 最終文字 |
| achievement_id / fact | 來源事實 |
| verification_status | verified / self_reported / unverified（只要不是 verified 就阻擋匯出） |
| rewrite_kind | verbatim / rephrased / keyword_aligned |
| numbers_check | 抽出 bullet 中所有數字與百分比，檢查是否存在於 fact 或 metric 欄位中（deterministic） |
| entities_check | 專有名詞（技術、公司、證照）是否在 fact、skills_json 或 skill_attestations 中 |
| visibility_check | 是否引用 confidential 紀錄（是則阻擋） |
| added_keywords | 新增的 keyword 及其 attestation 時間 |

規則：只要有任一 bullet 檢查失敗，`resume_versions.approved_at` 就不能被設定（UI 的核准按鈕會 disabled）。

---

## 9. Cover letter 與申請表答案

- 和 resume 共用同一套「只能引用 verified achievements」的機制；cover letter 的每個段落都標記它引用的 `achievement_id`。
- 公司資訊（為何想加入）只能來自使用者提供的研究筆記或公開來源摘要，而且必須附上 URL。LLM 不得自己「想像」公司文化。
- 申請表常見題目（簽證、薪資、可到職日、搬遷意願）**一律從 profile 的明確欄位填入**。簽證狀態用 `CONFIRMED_AVAILABLE | CONFIRMED_UNAVAILABLE | NOT_SPECIFIED | UNKNOWN`，絕不推論。
- 所有答案只產生草稿，由使用者在對方網站上親自貼上與送出（參考 career-ops 的「The script never POSTs」）。

---

## 10. Gmail API 與 Google Calendar API（求職 tracker）

### 10.1 Gmail

| 事實 | 來源 | 狀態 |
|---|---|---|
| `gmail.readonly`、`gmail.metadata`、`gmail.compose` 屬於 **Restricted**；`gmail.send` 屬於 Sensitive；`gmail.labels` 屬於 Non-sensitive | developers.google.com/workspace/gmail/api/auth/scopes | VERIFIED |
| Restricted scope 需經 restricted-scope verification；若在伺服器上儲存或傳輸 restricted 資料，需做 security assessment | 同上 | VERIFIED |
| 不需要 verification 的情況包括：「if you are the only user of your app」、「used by only a few users, all of whom are known personally to you」、「development, testing, or staging phases」 | developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification | VERIFIED |
| External user type 且 publishing status 為 **Testing** 的專案，refresh token **7 天後過期**（除非只要求 name、email、profile 等基本 scope） | developers.google.com/identity/protocols/oauth2 | VERIFIED |
| 每個 Google 帳號、每個 OAuth client 最多 100 個 refresh token，超過時最舊的會被自動作廢；6 個月沒用的 token 失效；若 token 含 Gmail scope，使用者改密碼後也會失效 | 同上 | VERIFIED |

**影響與建議**：
- 單人使用時，可以把 consent screen 留在 Testing，並把自己加為 test user，免 verification。代價是 **每 7 天要重新授權一次**，Task Scheduler 的自動同步會在第 8 天失敗，必須偵測到 `invalid_grant` 時提示使用者重新登入。
- 另一個選項是把 app 切到「In production」但不提交 verification：使用者會看到「unverified app」警告，Google 文件說只有自己使用時不需要 verification。至於 production 未驗證狀態下 restricted scope 的 token 壽命與使用者上限細節，**UNVERIFIED**，需實作時再測試。
- 如果使用者有 Google Workspace 帳號，Internal app 可以避開這些限制。但這不適用於個人 Gmail，也 **不應使用公司的 Workspace**（公司政策與機密資料風險）。
- **MVP 建議**：tracker 不接 Gmail，改用「貼上或轉寄郵件內容 → 本機解析」。Gmail 同步列為 Phase 2 的可選 provider（使用 `gmail.readonly` 搭配 label 篩選，只讀取 `label:job-search` 的郵件），並且有 mock 實作。
- 郵件內容屬於 untrusted input，不得觸發任何動作；絕不使用 `gmail.send` 或 `gmail.compose` 自動寄信（human approval 規則）。

### 10.2 Google Calendar

- Calendar API 文件列出 `calendar.events`（所有日曆的事件讀寫）、`calendar.events.owned`、`calendar.app.created`（只管理 app 自己建立的次要日曆）、`calendar.readonly`、`calendar.events.freebusy`，並建議「choose the most narrowly focused scope」（VERIFIED）。各 scope 屬於 sensitive 或 non-sensitive 的分類，在該頁沒有標示（**UNVERIFIED**）。
- 建議用 `calendar.app.created`：在獨立的「Job Search」日曆寫入面試事件，最小權限。7 天 Testing token 限制同樣適用，除非只用基本 scope。
- 更簡單的替代方案：產生 `.ics` 檔讓使用者自己匯入（零 OAuth）。**建議 MVP 先做 .ics 匯出**（Reactive Resume v6 也採用「export calendar events」的做法，README VERIFIED）。

---

## 未解問題（UNKNOWN / 待驗證）

- Greenhouse 與 Lever 官方 parser 對多欄 PDF 的實際表現（沒有一手測試資料）。
- 是否有某個 RenderCV theme 在關閉 icon 後抽字順序最理想（待實作時對 9 個 theme 跑 round-trip 比較）。
- Word COM 在 Task Scheduler 非互動模式下能否運作（Microsoft 官方不支援 Office server-side automation，待確認）。
