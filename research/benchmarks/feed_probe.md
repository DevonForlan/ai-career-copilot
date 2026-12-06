# Feed Probe Results（RSS / Atom / API 實測）

- 探測日期：2026-12-06（約 09:30 UTC）
- 方法：`curl -s -L --max-time 20~45 -A "Mozilla/5.0 (feed-probe; personal research)"`，記錄最終 HTTP status、Content-Type、重新導向後 URL、根元素（`<rss>` / `<feed>` / JSON `hits`）、item/entry 數量、最新一筆日期。
- 這是**真實網路請求的結果**（非 mock）。單次探測，不代表長期可用性；正式使用前排程器應每次記錄 status。
- Windows 註記：arXiv 首次探測回 `000`，原因是 Windows schannel 憑證撤銷檢查失敗（`CRYPT_E_REVOCATION_OFFLINE`），加 `--ssl-no-revoke` 後 200。實作若用 Python `httpx`/`urllib`（OpenSSL/certifi）不受此影響，但若在公司網路環境用 curl 需留意。

## 1. 可直接使用（200 且為有效 feed）

| 名稱 | URL | Status | 格式 | items | 最新日期 | 備註 |
|---|---|---|---|---|---|---|
| MongoDB Blog | https://www.mongodb.com/company/blog/rss | 200 | RSS | 150 | 2026-12-02 | `https://www.mongodb.com/blog/rss` 會 301 到此 URL；請直接用最終 URL |
| GitHub releases: mongodb/mongo | https://github.com/mongodb/mongo/releases.atom | 200 | Atom | 10 | 2026-11-11 | 只有 tag-based 條目，內容常很少；release notes 需到 docs |
| GitHub tags: mongodb/mongo | https://github.com/mongodb/mongo/tags.atom | 200 | Atom | 10 | 2026-11-11 | 含 rc tag，需過濾 |
| GitHub releases: apache/kafka | https://github.com/apache/kafka/releases.atom | 200 | Atom | 10 | 2026-12-06 | |
| GitHub releases: debezium/debezium | https://github.com/debezium/debezium/releases.atom | 200 | Atom | 10 | 2026-11-19 | |
| GitHub releases: mongodb/mongo-python-driver | https://github.com/mongodb/mongo-python-driver/releases.atom | 200 | Atom | 10 | 2026-11-25 | |
| Debezium Blog (Atom) | https://debezium.io/feed.xml | 200 | Atom | 20 | 2026-12-02 | |
| Debezium Blog (RSS) | https://debezium.io/blog.atom | 200 | RSS（檔名是 .atom 但內容是 `<rss>`） | 20 | 2026-12-02 | 解析器要依內容判斷，不要依副檔名 |
| Confluent Blog | https://www.confluent.io/rss.xml | 200 | RSS | 10 | 2026-12-02 | `/blog/feed/` 為 404 |
| Netflix Tech Blog | https://netflixtechblog.com/feed | 200 | RSS (Medium) | 10 | 2026-11-30 | Medium feed 只含最近 10 篇 |
| Discord Blog | https://discord.com/blog/rss.xml | 200 | RSS | 100 | 2026-11-24 | 全站 blog（非僅工程），需關鍵字過濾 |
| Shopify Engineering | https://shopify.engineering/blog.atom | 200 | Atom | 446 | 2026-12-04 | |
| Pinterest Engineering | https://medium.com/feed/pinterest-engineering | 200 | RSS (Medium) | 10 | 2026-12-01 | |
| Airbnb Engineering | https://medium.com/feed/airbnb-engineering | 200 | RSS (Medium) | 10 | 2026-11-17 | |
| Stripe Blog | https://stripe.com/blog/feed.rss | 200 | RSS | 10 | 2026-12-03 | 全站 blog，工程文章比例低 |
| Datadog Blog | https://www.datadoghq.com/blog/index.xml | 200 | RSS | 100 | 2026-12-04 | 行銷文章多 |
| Datadog Engineering | https://www.datadoghq.com/blog/engineering/index.xml | 200 | RSS | 100 | 2026-12-01 | 優先用這個 |
| Meta Engineering | https://engineering.fb.com/feed/ | 200 | RSS | 9 | 2026-12-04 | |
| Slack Engineering | https://slack.engineering/feed/ | 200 | RSS | 8 | 2026-07-14 | 更新慢 |
| Dropbox Tech | https://dropbox.tech/feed | 200 | RSS | 10 | 2026-11-05 | |
| GitHub Blog (engineering) | https://github.blog/engineering/feed/ | 200 | RSS | 10 | 2026-12-02 | 實際被導向 `https://blog.github.com/feed/`（全站 feed，而非 engineering 分類）— 需再確認 |
| Cloudflare Blog | https://blog.cloudflare.com/rss/ | 200 | RSS | 20 | 2026-12-03 | |
| Databricks Blog | https://www.databricks.com/feed | 200 | RSS | 10 | 2026-12-04 | 廠商 blog |
| Hugging Face Blog | https://huggingface.co/blog/feed.xml | 200 | RSS | 928 | 2026-12-04 | |
| OpenAI News | https://openai.com/news/rss.xml | 200 | RSS | 1447 | 2026-12-05 | |
| InfoQ | https://feed.infoq.com/ | 200 | RSS | 15 | 2026-12-06 | `https://www.infoq.com/feed/` 會導到此 |
| The New Stack | https://thenewstack.io/feed/ | 200 | RSS | 26 | 2026-12-05 | 二手新聞 |
| Thoughtworks Insights | https://www.thoughtworks.com/rss/insights.xml | 200 | RSS | 2542 | 2026-12-04 | 量大，需過濾 |
| Data Engineering Weekly | https://www.dataengineeringweekly.com/feed | 200 | RSS (Substack) | 20 | 2026-11-30 | newsletter |
| Seattle Data Guy | https://seattledataguy.substack.com/feed | 200 | RSS (Substack) | 20 | 2026-11-30 | newsletter |
| ByteByteGo | https://blog.bytebytego.com/feed | 200 | RSS (Substack) | 20 | 2026-12-05 | newsletter，常為摘要/付費牆 |
| TLDR Data | https://tldr.tech/api/rss/data | 200 | RSS | 20 | 2026-12-03 | 第一筆 pubDate 為 2018（channel 層級日期），item 日期正常 |
| TLDR AI | https://tldr.tech/api/rss/ai | 200 | RSS | 20 | 2026-12-04 | 同上 |
| charity.wtf | https://charity.wtf/feed | 200 | RSS | 20 | 2026-12-06 | 個人 blog（observability） |
| Planet PostgreSQL | https://planet.postgresql.org/rss20.xml | 200 | RSS | 30 | 2026-12-05 | 聚合器，可作對照 |
| HN front page (hnrss) | https://hnrss.org/frontpage | 200 | RSS | 20 | 2026-12-06 | 第三方服務 |
| arXiv API (cs.DB) | https://export.arxiv.org/api/query?search_query=cat:cs.DB&sortBy=submittedDate&sortOrder=descending&max_results=2 | 200 | Atom | 2 | 2026-12-06 | 需 `--ssl-no-revoke`（見上）。arXiv API 使用規範要求節流（約每 3 秒 1 次）— 見 CONTENT_AUTOMATION_RESEARCH |
| arXiv RSS cs.DB / cs.IR / cs.CL | https://rss.arxiv.org/rss/cs.DB （.IR / .CL 同格式；可用 `cs.DB+cs.IR` 合併） | 200 | RSS | 0 | lastBuildDate 2026-12-06 | 探測日為週日，arXiv 週末不發布新公告，所以 0 items 屬正常；平日應有內容（UNVERIFIED，未於平日重測） |
| HN Algolia API | https://hn.algolia.com/api/v1/search_by_date?query=mongodb&tags=story&hitsPerPage=1 | 200 | JSON | 1 hit | — | 免金鑰 |

## 2. 失敗或非 feed

| 名稱 | URL | Status | 結果 / 建議 |
|---|---|---|---|
| MongoDB Developer Center | https://www.mongodb.com/developer/rss.xml 、/developer/feed.xml | 404 | 無已知 feed。Developer Center 文章多數也會出現在 company blog feed（UNVERIFIED） |
| MongoDB engineering 分類 | https://www.mongodb.com/blog/channel/engineering-blog/rss | 404 | 無分類 feed；從主 feed 依 category 過濾 |
| MongoDB Server Release Notes | https://www.mongodb.com/docs/manual/release-notes/ | 200 HTML | 無 feed。頁面列出 7.0 / 8.0 / 8.3 / 9.0 的 release notes。需「HTML 擷取 + 內容 hash diff」偵測更新，或改看 GitHub tags.atom 作觸發 |
| MongoDB Atlas Changelog | https://www.mongodb.com/docs/atlas/release-notes/changelog/ | 200 HTML | 無 feed，同上用 diff |
| MongoDB Community Forums | https://www.mongodb.com/community/forums/latest.rss | 200 → 導向 /community HTML | 非 feed（論壇平台可能已更換），UNKNOWN |
| MongoDB JIRA RSS | jira.mongodb.org SearchRequest RSS | 403 | 不可匿名使用 |
| Confluent `/blog/feed/` | https://www.confluent.io/blog/feed/ | 404 | 用 `/rss.xml` |
| Apache Kafka 網站 | https://kafka.apache.org/feed.xml | 404 | 用 GitHub releases.atom；kafka.apache.org/blog 是 HTML |
| Uber Engineering | https://www.uber.com/blog/engineering/rss/ 等 3 種變體 | 406 | 拒絕非瀏覽器請求（bot 防護）。**不要**偽裝瀏覽器繞過；改由 HN/newsletter 間接發現 |
| LinkedIn Engineering | https://engineering.linkedin.com/blog.rss.html（404）、https://www.linkedin.com/blog/engineering/feed（200 但為 HTML） 、…/rss（404） | — | 無可用 feed。且依專案規則不得爬 linkedin.com → 列為「人工閱讀」來源 |
| The Batch (DeepLearning.AI) | https://www.deeplearning.ai/the-batch/feed/ 、/feed/ | 404 | 無已知 feed，用 email 訂閱或人工 |
| hnrss 關鍵字搜尋 | https://hnrss.org/newest?q=mongodb | 502 | 第三方服務當下故障（frontpage 正常）；以 Algolia API 為主 |
| Reddit r/mongodb .rss | https://www.reddit.com/r/mongodb/.rss 、/new/.rss | 404（body 為空 Atom） | Reddit 對匿名 feed 回 404/429；且 2025-11 起 Data API 需申請核准（見研究文件）。目前視為**不可用** |
| Reddit r/dataengineering .rss | https://www.reddit.com/r/dataengineering/.rss | 429 | 同上 |
| Reddit JSON | https://www.reddit.com/r/mongodb/new.json | 403 | 同上 |
| Anthropic News | https://www.anthropic.com/news/rss.xml | 404 | 無已知官方 feed |
| Airbyte Blog | https://airbyte.com/blog/rss.xml | 404 | 未找到 |

## 3. 結論

- 第 1 節共 39 列（arXiv RSS 一列含 3 個分類，合計 41 個端點）確認回 200 且為有效 feed/API；Reddit、Uber、LinkedIn Eng、The Batch、MongoDB docs/changelog 無可用 feed。
- MongoDB 官方技術變更（Server / Atlas release notes）**沒有** RSS — 這正是一級來源中最重要的一類，需要一個「頁面 diff」型 collector（抓 HTML → 抽主內容 → 正規化 → hash 比對 → 有變更才產生 topic candidate）。
- GitHub `releases.atom` 對 Kafka / Debezium / MongoDB driver 都穩定，可作為「版本事件」觸發器。
- 原始探測輸出保存在本機 scratchpad（未納入版控）；設定檔版本見 `examples/sources.example.yaml`。
