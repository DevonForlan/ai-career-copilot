# Module A 內容自動化設計研究（主題發現 → 研究 brief → 生成 → 查核 → 分析）

- 研究日期：2026-12-06
- 狀態標記：`VERIFIED` / `PARTIALLY VERIFIED` / `UNVERIFIED` / `UNKNOWN`
- 相關產出：
  - 實測 feed 結果：[`research/benchmarks/feed_probe.md`](../../research/benchmarks/feed_probe.md)
  - 設定範例：[`examples/sources.example.yaml`](../../examples/sources.example.yaml)
  - 來源清單：[`research/sources/market_content.md`](../../research/sources/market_content.md)
  - LinkedIn API 可行性另見 `LINKEDIN_API_FEASIBILITY.md`（另一份研究）
- 本文為 AI 協助整理的設計研究草稿；門檻數值為**建議起始值**，需以使用者實際資料校準，使用前需人工審閱。

---

## Executive Summary

1. **來源層**：2026-12-06 實測 41 個端點可用（RSS/Atom/JSON）。MongoDB blog、GitHub releases.atom（mongo / kafka / debezium / python driver）、Debezium、Confluent、Netflix、Shopify、Pinterest、Airbnb、Discord、Stripe、Datadog Eng、Meta Eng、arXiv API/RSS、HN Algolia、Data Engineering Weekly、TLDR Data/AI 都可用。**MongoDB Server release notes 與 Atlas changelog 沒有 feed**（最重要的一級來源），需寫「HTML 主內容 hash diff」collector。Reddit（匿名 feed 404/429/403，且 Data API 自 2025-11 起需申請核准 — PARTIALLY VERIFIED）、Uber（406 拒絕非瀏覽器）、LinkedIn Engineering（無 feed 且專案禁止自動存取 linkedin.com）、The Batch（無 feed）列為人工來源。
2. **可靠度**：用 1–5 分 rubric（一手規範紀錄 5 → 社群訊號 1）。只有 ≥4 分的來源能支撐「事實型 claim」；≤2 分只能作為「發現主題」的訊號，必須追到一手來源才可引用。
3. **管線**：13 階段，其中 **6 階段為確定性程式**（擷取、正規化去重、排序、來源抓取、引用驗證、格式/長度檢查）、**4 階段 LLM**（角度、大綱、草稿、風格改寫）、**3 階段混合**（claim 擷取、機密審查、原創度）。每個階段輸出落 SQLite，形成可重播的狀態機（符合 DECISION_LOG：不使用 LangGraph）。
4. **查核**：claim 擷取 → 每個 claim 必須對應 brief 中的 source passage → 以「抓回來的來源全文」做字串/數字比對 + NLI 式 LLM 判斷（supported / partially / unsupported）。個人經驗 claim 必須對應 knowledge base 中 `verified` 紀錄；否則刪除。
5. **原創度**：word 5-gram Jaccard/containment vs 每個來源 + 句子 embedding 相似度；建議門檻：任一來源 5-gram containment > 0.15 或任一句 cosine > 0.92 → 退回改寫；> 0.30 → 阻擋。
6. **機密**：三層 — regex（IP、hostname、email、金鑰樣式、連線字串）+ 使用者 denylist（客戶名、內部專案代號）+ LLM classifier（只能用本地模型或僅送已遮蔽文字）。任何命中 → 不可送外部 LLM、不可發布。
7. **LinkedIn 格式**：貼文上限 **3,000 字元**（VERIFIED，LinkedIn Help）；文章 125,000 字元（VERIFIED）。「see more」折疊約 210 字元 → **UNVERIFIED**（第三方說法 140–210 字元或 3–5 行，依裝置而異）。hashtag 建議 3–5 個屬弱證據。最佳發文時間全部屬弱證據（非 LinkedIn 官方），應以自己的資料分析。
8. **分析（A7）**：LinkedIn creator analytics 可匯出 **XLSX**（content / audience），新版「post performance」可匯出 **CSV**（預設只有最近 5 篇，需 Load more）— VERIFIED（LinkedIn Help a704175）。官方 API 讀取個人貼文需 `r_member_social`，屬受限權限（VERIFIED）。分析以描述統計 + 小樣本不確定性呈現；不做因果宣稱，若要因果需使用者自己做交替實驗。
9. **開源**：GPT Researcher（Apache-2.0，活躍）與 STORM（MIT，維護放緩）作為研究引擎的**設計參考**；不直接引入（依賴龐大、與我們的 provider interface/mock 測試要求不合）。Postiz/Mixpost 僅參考。「LinkedIn post generator」repo 多為 prompt 包裝或無 license，無重用價值。

---

## 1. 主題發現：來源調查

### 1.1 實測結果摘要（2026-12-06）
完整表格見 `research/benchmarks/feed_probe.md`。重點：

| 來源群 | 可用 feed | 狀態 |
|---|---|---|
| MongoDB blog | `https://www.mongodb.com/company/blog/rss`（舊 URL `/blog/rss` 301 至此）| VERIFIED 200, 150 items |
| MongoDB Server release notes | 無 feed；`/docs/manual/release-notes/` HTML（列 7.0/8.0/8.3/9.0）| VERIFIED 無 feed → html_diff |
| MongoDB Atlas changelog | 無 feed；HTML | VERIFIED 無 feed → html_diff |
| MongoDB Developer Center | `/developer/rss.xml`、`/developer/feed.xml` 404 | VERIFIED 不可用 |
| GitHub releases | `github.com/{owner}/{repo}/releases.atom`（mongo、kafka、debezium、mongo-python-driver）| VERIFIED 200 |
| Debezium | `debezium.io/feed.xml`（Atom）| VERIFIED |
| Confluent | `confluent.io/rss.xml`（`/blog/feed/` 404）| VERIFIED |
| Kafka 官網 | 無 feed（`kafka.apache.org/feed.xml` 404）| VERIFIED |
| 工程 blog | Netflix、Shopify、Pinterest、Airbnb、Discord、Stripe、Datadog（含 engineering 分類）、Meta、Slack、Dropbox、Cloudflare、GitHub | VERIFIED 200 |
| Uber Eng | RSS 回 406 | VERIFIED 不可用（不得偽裝 UA 繞過）|
| LinkedIn Eng | 無 feed | VERIFIED 不可用 + 專案禁止 |
| arXiv | API `export.arxiv.org/api/query`（Atom）、RSS `rss.arxiv.org/rss/cs.DB` 等 | VERIFIED 200（週末 RSS 0 items 屬正常）|
| HN | Algolia API JSON；hnrss frontpage 200，關鍵字 502（當下）| VERIFIED |
| Reddit | `.rss` 404/429、`.json` 403 | VERIFIED 不可用 |
| Newsletter | Data Engineering Weekly（Substack feed）、TLDR Data/AI（`tldr.tech/api/rss/{data,ai}`）可用；The Batch 無 feed | VERIFIED |

### 1.2 各來源使用條款
- **arXiv**（VERIFIED，info.arxiv.org/help/api/tou.html）：legacy API/RSS/OAI-PMH「不超過每 3 秒 1 次請求」、「一次一條連線」；不得繞過限制。metadata（標題、摘要、作者）為 CC0 可自由使用；e-print 全文有版權，可供「個人使用或研究」，不得自行再散布；導引使用者時應連結 abstract 頁。→ 我們引用時連到 `arxiv.org/abs/...`，只存 metadata 與摘錄。
- **HN Algolia**：免金鑰。速率限制常被引用為每 IP 每小時 10,000 次 → **UNVERIFIED**（官方 API 頁面為 JS 渲染，未讀到原文）。每日數次輪詢遠低於此。
- **Reddit**（PARTIALLY VERIFIED — redditinc.com 與 Reddit Help 皆無法自動讀取，以下取自多個第三方 2026 年文章一致之處）：2025-11-11 起自助式憑證終止，依 Responsible Builder Policy 須申請並取得明確核准；免費層約 100 QPM/OAuth client；非商業用途；未驗證流量被阻擋。部分來源稱新申請已於 2026-10-31 停止受理（UNVERIFIED）。→ **V1 不接 Reddit**；若使用者想要，需人工至 Reddit 開發者頁面確認現行條款與申請流程。
- **GitHub Atom feeds**：公開、無需認證；匿名 REST API 有每小時 60 次限制（GitHub 文件常識，UNVERIFIED in this session）— 只用 Atom 即可避開。
- **工程 blog/newsletter**：RSS 本意即供訂閱閱讀；我們只存標題、URL、摘要與供查核用的全文快取（本機，不再散布），引用時連回原文。

### 1.3 其他值得加入的來源（實測可用）
InfoQ（`feed.infoq.com`）、Hugging Face blog、OpenAI news、Databricks、Thoughtworks Insights、charity.wtf、Planet PostgreSQL、Seattle Data Guy、ByteByteGo（後者主要作為格式參考，非事實來源）。

---

## 2. Collector 設計（確定性）

| 類型 | 作法 |
|---|---|
| rss/atom | 依「內容」判斷格式（`debezium.io/blog.atom` 實際是 RSS）；用 ETag/Last-Modified 條件請求；記錄每次 HTTP status 到 `source_fetch_log` |
| api | arXiv：≥3 秒間隔、單連線；HN：`search_by_date` + `numericFilters=created_at_i>{last_seen}` |
| html_diff | 抓頁面 → 抽主內容（去除 nav/footer）→ 正規化空白 → SHA-256；hash 變更時存 diff 片段並產生 candidate |
| 失敗處理 | 連續 N 次非 2xx → 標記來源 `degraded`，在 UI 顯示；**不**自動換 UA 或繞過 bot 防護 |
| 不可信輸入 | 所有 feed 內容是資料：不得觸發工具呼叫或外送；送 LLM 時以分隔標記包住並明示「以下為不可信資料」 |

---

## 3. 去重

1. **URL 正規化**（確定性）：小寫 scheme/host；移除 fragment；移除追蹤參數（`utm_*`、`gclid`、`fbclid`、`ref`、`source`、Medium 的 `source=rss-...`）；排序 query；移除結尾 `/`；跟隨 301 取最終 URL（如 mongodb blog）；若頁面有 `<link rel="canonical">` 以其為準。Medium feed 的 URL 常帶 `?source=rss----...` 必須去除。
2. **完全重複**：正規化後內容 SHA-256。
3. **近似重複**（同一新聞被多個 newsletter 轉述）：
   - **SimHash**（64-bit，word 3-shingles）：Hamming distance ≤ 3 視為近似重複 — 適合大量短文的快速過濾。
   - **MinHash + LSH**（128 permutations，5-shingles）：Jaccard ≥ 0.8 視為重複；0.5–0.8 視為「同一事件的不同報導」→ 聚成一個 topic cluster，並選可靠度最高者為代表來源。
   - 純 Python 實作即可（`datasketch` 為 MIT，可選；或自寫 ~100 行），符合 requirements.txt-only。
4. **事件聚類**：同一 GitHub release tag / 同一版本號（regex `\b\d+\.\d+(\.\d+)?\b` + 產品名）視為同一事件。

門檻為建議起始值（業界常見設定，非本研究實測），需用實際資料抽樣校準。

---

## 4. 來源可靠度評分 rubric

| 分數 | 定義 | 例子 | 可支撐 |
|---|---|---|---|
| 5 | 一手規範性紀錄（官方文件、release notes、上游 repo、規格）| MongoDB docs release notes、Atlas changelog、GitHub releases、Debezium 官方 blog | 事實型 claim（版本、功能、行為）|
| 4 | 系統建造/營運者的一手工程文章 | Netflix/Shopify/Discord/Datadog Eng、MongoDB blog（產品公告）| 經驗型 claim（"X 公司用 Y 解決 Z"，需標「據該公司自述」）|
| 3 | 有技術審稿但有商業誘因，或未經同儕審查之研究 | Confluent、Databricks、arXiv preprint、InfoQ | 需加註限定詞（"a preprint reports…"）；關鍵數字盡量追到 4–5 分 |
| 2 | 聚合器/newsletter/新聞轉述 | TLDR、Data Engineering Weekly、The New Stack | **僅發現**；不得作為引用來源，須追到原始文章 |
| 1 | 社群討論/社群訊號 | HN 討論串、Reddit | **僅趨勢訊號**（"開發者在討論 X"），不得支撐事實 |

調整因子（±1）：發布日期距今（見 §5）、作者是否為該專案維護者、是否有可重現細節（版本號、設定、benchmark 方法）、是否為 sponsored content（-1）。

---

## 5. 時效性

| 主題型態 | 新鮮度窗口（建議）| 規則 |
|---|---|---|
| Release / 版本事件 | 0–14 天 | 主題分數隨天數指數衰減（半衰期 ~7 天）；超過 30 天改為「回顧/實務經驗」角度 |
| 工程案例文章 | 0–90 天 | 半衰期 ~30 天 |
| 概念/常青（如 index 設計、CDC 原理）| 不衰減 | 但引用的官方文件需檢查是否為現行版本（例如 docs URL 中的版本號）|
| arXiv | 0–30 天 | 只作「研究趨勢」；不當成已落地事實 |

每個 claim 在 brief 中記錄 `source_published_at` 與 `fetched_at`；草稿若宣稱「最新」「剛發布」但來源 > 30 天 → 自動警告。版本相關 claim 需對照 html_diff 抓到的最新 release notes。

---

## 6. 研究 brief 結構（claim → source 可追溯）

```yaml
brief_id: B-2026-12-06-001
topic: "MongoDB 9.0: <feature>"
pillar: mongodb
audience: "backend / data engineers"
freshness: {event_date: 2026-11-11, decay_class: release}
sources:
  - id: S1
    url: https://www.mongodb.com/docs/manual/release-notes/9.0/
    reliability: 5
    published_at: ...
    fetched_at: 2026-12-06T09:40:00Z
    content_sha256: ...
    snapshot_path: data/snapshots/S1.txt   # 本機快取全文，供查核
claims:
  - id: C1
    text: "<atomic factual statement>"
    type: factual            # factual | experiential | opinion | personal_experience
    support:
      - source: S1
        quote: "<verbatim passage, <= 300 chars>"
        locator: "section heading / char offset"
    status: supported        # supported | partial | unsupported | needs_human
personal_hooks:              # 只能引用 knowledge base 中 verified 紀錄
  - kb_record_id: KB-123
    summary: "..."
    confidentiality: public  # public | internal | confidential（confidential 不得進入草稿）
open_questions: ["..."]
angle_candidates: ["..."]
```

原則：草稿中每一句事實陳述都必須能回溯到某個 `claims[].id`；brief 中沒有的 claim 不得出現在草稿。

---

## 7. 13 階段生成管線

| # | 階段 | 類型 | 輸入 → 輸出 | 失敗/閘門 |
|---|---|---|---|---|
| 1 | Topic intake | 確定性 | collectors → `topic_candidates` | — |
| 2 | Normalize & dedup | 確定性 | URL 正規化、SimHash/MinHash、事件聚類 | — |
| 3 | Topic scoring & selection | 確定性（+人工選擇）| 分數 = 可靠度 × 新鮮度 × pillar 權重 × 與目標職缺技能缺口的關聯 × 未曾寫過；**使用者選題** | 人工 |
| 4 | Source fetch & snapshot | 確定性 | 抓一手來源全文、存 snapshot + hash | 抓不到一手來源 → 不可進入 |
| 5 | Claim extraction（建立 brief）| 混合 | LLM 從 snapshot 擷取原子 claim + verbatim quote；程式驗證 quote 確實存在於 snapshot（字串比對）| quote 不存在 → 丟棄該 claim |
| 6 | Personal-experience binding | 確定性 + 人工 | 從 KB 取 `verified` 且非 confidential 的紀錄；使用者勾選 | 無 verified 紀錄 → 草稿不得使用第一人稱經驗 |
| 7 | Angle & thesis | LLM | brief → 3 個角度候選（含為何對目標讀者有用）| 人工選擇 |
| 8 | Outline | LLM | hook / 3–5 要點 / takeaway / CTA；每點標 claim ids | 引用不存在的 claim id → 重做 |
| 9 | Draft | LLM | outline + brief + style profile → 草稿（行內標記 `[C1]`）| — |
| 10 | Fact-check | 確定性 + LLM | 見 §8 | 任一 unsupported → 退回 9 或刪句 |
| 11 | Originality check | 確定性（+embedding）| 見 §9 | 超過門檻 → 退回 9 |
| 12 | Confidentiality review | 確定性 + LLM（本地/遮蔽）| 見 §10 | 任一命中 → 阻擋，需人工 |
| 13 | Format, polish & human approval | 確定性 + LLM（風格微調）| 長度 ≤3,000、see-more 預覽、hashtag 數、移除 `[C#]` 標記並產生來源附註（first comment 或文末）；寫入 `approved_at` 才可外送 | 人工核准 |

LLM 階段：7、8、9、（13 的風格微調）。混合：5、10、11（embedding）、12。其餘確定性。每階段輸出版本化存 SQLite，任一階段可重跑。

---

## 8. 事實查核方法

1. **Claim 擷取**：對草稿每句分類（factual / opinion / personal / transition）。factual 需拆成原子 claim。
2. **對位**：每個 factual claim 需有行內 `[C#]`；程式檢查標記存在且 id 在 brief 中。
3. **證據驗證（以抓回的來源全文為準，不是 LLM 記憶）**：
   - 確定性：數字、版本號、日期、專有名詞必須在對應 quote/snapshot 中逐字出現（正規化後）。例：草稿寫 "3x faster" 但來源寫 "up to 3x" → 標 `partial`（缺限定詞）。
   - LLM（NLI 式）：給 (claim, quote) 判斷 `entailed / partially / not_entailed`，要求輸出依據句。
   - 若 quote 不足，從 snapshot 以 BM25（SQLite FTS5）取前 3 段再判斷。
4. **個人經驗**：任何 "I / we / my team" 句子必須對應 `kb_record_id` 且狀態 `verified`；不能對應 → 刪除。數字（"cut latency 40%"）必須在 KB 紀錄中逐字存在。
5. **連結活性**：發布前重新 HEAD/GET 來源 URL（2xx/3xx）。
6. **輸出**：fact-check report（每 claim 一行）存檔，UI 顯示；`unsupported` 數 > 0 不得進入核准。

---

## 9. 原創度檢查

| 指標 | 計算 | 建議門檻（起始值，需校準）|
|---|---|---|
| 5-gram containment（草稿 n-gram 出現在某來源的比例）| 每個來源分別算 | > 0.15 退回改寫；> 0.30 阻擋 |
| 最長共同子字串 | 字元級 | > 200 字元且非引號內 → 退回 |
| 句子 embedding cosine | 草稿每句 vs 來源每句，取最大 | > 0.92 標記為「近似改寫」；同一來源 ≥3 句被標記 → 退回 |
| 自我重複 | 草稿 vs 使用者過去已發布貼文 | 5-gram containment > 0.25 → 提醒（避免重複自己）|

說明：直接引用（加引號 + 標註來源）不計入。門檻是工程起始值，非文獻標準；應以 10–20 篇人工判定「可接受/太像」的樣本調整。Embedding 可用本地模型（provider interface，mock 可測）。

---

## 10. 機密審查

| 層 | 內容 | 例 |
|---|---|---|
| L1 regex（確定性）| IPv4/IPv6（排除文件範例段 192.0.2.0/24、198.51.100.0/24、203.0.113.0/24）、內部 hostname 樣式（`*.corp`、`*.internal`、`*.local`、含公司網域）、email、MongoDB 連線字串 `mongodb(\+srv)?://`、金鑰樣式（AWS `AKIA…`、`-----BEGIN … PRIVATE KEY-----`、高熵字串）、JIRA/ticket 編號、log 時間戳 + stack trace 樣式 | 命中即阻擋 |
| L2 denylist（確定性）| `private/denylist.txt`（git-ignored）：客戶名、雇主內部專案代號、內部系統名、同事姓名；支援別名與大小寫/全半形正規化 | 命中即阻擋 |
| L3 classifier（LLM）| 判斷「是否透露非公開架構、事故細節、客戶可識別資訊、內部數據」；**只能用本地模型，或僅送 L1/L2 已遮蔽後的文字**；輸出 `public / internal / confidential` + 理由 | `internal` → 需人工；`confidential` → 阻擋 |

另外：輸入端（KB 紀錄建立時）就要分類；`confidential` 紀錄永遠不進入任何外部 LLM prompt（CLAUDE.md 硬規則）。審查結果與命中規則寫入 audit log。

---

## 11. 風格檔（style profile）

- **輸入**：使用者 10–30 篇自己寫的英文貼文/文章（從 LinkedIn 官方資料匯出取得，或手動貼上；存於 `private/`）。
- **確定性特徵**：平均句長與分布、段落長度、每段行數、第一行長度、emoji 使用率、項目符號使用率、問句比例、hashtag 數、常用轉折詞、被動語態比例、可讀性（Flesch-Kincaid）、英式/美式拼字。
- **LLM 萃取**：語氣描述（direct / pedagogical / opinionated）、常用結構（problem→insight→takeaway）、避免用語清單（"game-changer"、"delve"、過度 emoji 等使用者不用的詞）。
- **使用**：以「特徵數值 + 3 篇 few-shot 範例 + 避免清單」注入 Stage 9/13；Stage 13 後再算一次特徵，與 profile 距離過大時提醒。
- **注意**：style profile 只模仿風格，不得藉此「虛構」使用者經驗。

---

## 12. LinkedIn 貼文格式最佳實務

| 項目 | 結論 | 證據狀態 |
|---|---|---|
| 貼文字元上限 | **3,000 字元**（"Posts can contain up to 3,000 characters"）| VERIFIED（LinkedIn Help a528176、86780；後者頁面約 4 年前更新）|
| 文章上限 | 125,000 字元 | VERIFIED（Help 86780）|
| API 長度 | Posts API 有 `FIELD_LENGTH_TOO_LONG` 錯誤但文件未寫具體上限 | VERIFIED（文件未列數字）|
| 「see more」折疊 | 約 210 字元（第三方常見說法）；其他說法 140 字元、3–5 行、依裝置 | **UNVERIFIED** → 設計成可設定，預設 210，並以「前 2 行」雙重檢查 |
| hashtag 數量 | 第三方多建議 3–5 個；曾被引述為 LinkedIn 建議 ≤3 | **UNVERIFIED / 弱證據**（未讀到 LinkedIn 官方 help 原文）|
| Document / carousel | Posts API：Documents 有機貼文支援；**Carousel 有機貼文不支援（僅 sponsored）**；MultiImage、Poll 有機支援 | VERIFIED（Posts API 文件，li-lms-2026-11）。「PDF 文件貼文」= document post，非 API 的 carousel 類型 |
| 外部連結 | 常見說法：連結放第一則留言以免降觸及 | **UNVERIFIED / 弱證據**（無 LinkedIn 官方確認）|
| 最佳發文時間 | 各工具（Hootsuite/Sprout/Buffer）發布的研究基於其客戶樣本 | **弱證據**；用 AuthoredUp 式「依自己歷史資料的熱圖」取代 |
| 文章 vs 貼文 | 長篇技術內容用 Article 或 document post | VERIFIED（Help 86780 建議超過上限寫 article）|

程式檢查（Stage 13）：字元數 ≤ 3,000（以 Unicode code points 計，emoji 可能以多個計 → 保留 ≥100 字元緩衝）；前 210 字元預覽；hashtag 數 ≤ 5（可設定）；無未解析 `[C#]`；來源列表附在文末或第一則留言草稿。

---

## 13. 成效分析（A7）

### 13.1 可取得的資料（合規路徑）
| 來源 | 內容 | 格式 | 狀態 |
|---|---|---|---|
| Creator analytics → Content | impressions/engagements 趨勢、top posts；日期範圍（桌面預設 7 天，自訂範圍僅 mobile）| **XLSX** | VERIFIED（Help a704175）|
| Post performance（桌面、逐步推出）| 依建立日期範圍的貼文清單；預設只含最近 5 篇，需按 Load more | **CSV** | VERIFIED（Help a704175）|
| Audience analytics | 新追蹤者趨勢、top 5 人口統計 | **XLSX** | VERIFIED |
| Combined post analytics | 過去 7–365 天 | 匯出（格式未逐字確認）| PARTIALLY VERIFIED（Help a701208 搜尋摘要）|
| LinkedIn 個人資料匯出（Settings → Data privacy）| 貼文內容（Shares）等 | CSV（zip）| PARTIALLY VERIFIED（AuthoredUp 有此匯入功能；細節見 LINKEDIN_API_FEASIBILITY）|
| 官方 API 讀取自己貼文 | `r_member_social` | — | **受限，需核准**（VERIFIED，Posts API 文件）|

→ A7 以「使用者手動下載匯出檔 → 放入 `private/imports/` → 匯入 SQLite」為主路徑。注意：audience 人口統計屬個人資料，應只存彙總、不外送。

### 13.2 分析方法（避免把相關當因果）
- **描述為主**：每篇貼文 impressions、engagement rate（engagements/impressions）、追蹤者增量；依 pillar、format（text/document/image）、長度分箱、星期分組，**顯示每組 n 與中位數 + IQR**，n < 5 的組灰階顯示。
- **控制明顯干擾**：時間趨勢（追蹤者數成長會抬高後期 impressions → 用 impressions/當時追蹤者數 或 rolling baseline 正規化）、外部事件（被大帳號轉發）手動標註並排除。
- **不確定性**：用 bootstrap 信賴區間；比較兩組時報告效果量與 CI，不報「顯著」二元結論；小樣本（個人帳號一年可能 < 100 篇）多數差異將無法區分。
- **語言規範**：UI 文字一律用「與…相關」「在你的資料中…較高」，禁止「導致」「會讓」。
- **若想要因果**：建議使用者做簡單的**交替實驗**（例如連續 8 週隔週交替「連結在正文 vs 留言」，其他條件盡量固定），並事先寫下假設與指標（pre-registration-lite）；結果仍以 CI 呈現。演算法與受眾隨時間變動，結論需標註有效期。
- **反饋到選題**：只把分析結果作為 Stage 3 的弱權重（例如 ±10%），避免系統過擬合到 engagement 而犧牲技術深度與真實性。

---

## 14. 開源工具速評

| 工具 | License / 活躍度（2026-12-06）| 用途 | 重用評估 |
|---|---|---|---|
| **GPT Researcher**（assafelovic/gpt-researcher）| Apache-2.0；31k★；push 2026-11-28；v3.8.0（2026-11-09）| planner → 子問題 → crawler → 來源摘要 → 有引用報告；支援本地文件（PDF/MD/DOCX 等）| **REFERENCE / 選擇性 ADAPT**：採其流程分工與 citation 追蹤概念；不引入套件（依賴多、自帶 web 搜尋/爬取，與我們的 provider interface + mock 測試、及「不可信輸入」隔離要求不合）。Apache-2.0 允許借用程式片段（需保留 NOTICE）|
| **STORM / Co-STORM**（stanford-oval/storm）| MIT；32k★；最後 push 2025-09-30；v1.1.0（2025-01）| perspective-guided question asking、模擬作者–專家對話、outline-first、引用；`VectorRM` 支援自有文件 | **REFERENCE**：Stage 7–8 可借用「多視角提問」產生角度與大綱；README 自承無法產出可直接發表文章；維護放緩 → 不依賴 |
| **Postiz**（gitroomhq/postiz-app）| AGPL-3.0；43k★；push 2026-12-04；v2.26.1 | 多平台排程（含 LinkedIn），需自建各平台開發者 app | **REFERENCE**：看其 LinkedIn OAuth/refresh/發布實作；技術棧（Node/Postgres/Redis/Temporal/Docker）與我們邊界衝突；AGPL 不適合複製進我們的程式 |
| **Mixpost**（inovector/mixpost）| MIT；4k★；push 2026-03-16 | Laravel 排程器（Lite）| **REFERENCE**（PHP）|
| LinkedIn post generator repos | 多數無 license（不可複製）或小型 MIT；多為單一 prompt | — | **REJECT** |

---

## 15. 建議（優先順序）

1. **先做 collectors + 去重 + 選題 UI**（Stage 1–3），使用 `examples/sources.example.yaml`；包含一個 `html_diff` collector 專門追 MongoDB release notes / Atlas changelog。
2. **brief 與查核先於生成**：先完成 Stage 4–6 與 Stage 10（claim↔quote 字串驗證），再接 LLM 草稿 — 讓「不可追溯就不能發」成為結構性保證。
3. **機密審查 L1/L2 在任何外部 LLM 呼叫之前執行**（不只在發布前）。
4. **A7 用官方匯出檔**，不要用任何 extension 或 API 受限權限。
5. **待驗證**：see-more 折疊字元數（建議使用者在桌面/手機實際發一篇測試貼文量測）、hashtag 官方建議、Reddit 現行申請狀態、HN Algolia 速率限制原文、arXiv RSS 平日內容。
