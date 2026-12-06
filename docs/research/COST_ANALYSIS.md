# 成本分析（AI Career Copilot）

- 價格檢查日期：**2026-12-06**（全部美元；每個數字都附來源，完整 URL 在 [`research/sources/ai_cost_image.md`](../../research/sources/ai_cost_image.md)）
- 標記方式：官方頁面讀到的數字標 `VERIFIED`；**不是來自官方頁面的數字一律標成「估計」（EST）**
- 用量模型和 token 數全部是**假設**，等 MVP 跑起來後要用 `llm_calls` 表的實際數據校正
- 這份文件不是財務建議；實際帳單以各家 console 為準

---

## 1. 官方價格表

### 1.1 Anthropic Claude（來源：platform.claude.com/docs/en/about-claude/pricing，VERIFIED）

| 模型 | Input / MTok | 5 分鐘 cache write | 1 小時 cache write | Cache hit | Output / MTok | Batch in / out |
|---|---|---|---|---|---|---|
| Claude Fable 5.2 | $8 | $10 | $16 | $0.20 | $40 | $4 / $20 |
| Claude Opus 5.5 | $4 | $5 | $8 | $0.20（0.05x） | $20 | $2 / $10 |
| Claude Sonnet 5.5 | $2 | $2.50 | $4 | $0.10（0.05x） | $10 | $1 / $5 |
| Claude Haiku 5.5（prompt ≤ 100K） | $0.10 | $0.125 | $0.20 | $0.01 | $0.50 | $0.05 / $0.25 |
| Claude Haiku 5.5（prompt > 100K） | $0.50 | $0.625 | $1 | $0.05 | $2.50 | $0.25 / $1.25 |

- Batch API 是 **50% 折扣**，可以和 prompt caching 疊加；fast mode 不能用 batch
- Web search 是 **$10 / 1,000 次**加 token 費；web fetch 工具**不另外收費**；US-only inference（`inference_geo: "us"`）是 1.1 倍
- **Claude API 沒有免費層或試用額度，最低儲值 $5**
- Claude 4.7 以後的 tokenizer，同樣文字大約會多 **30%** token。後面的估算已經用 30% 的預備金涵蓋
- Opus 5.5 和 Haiku 5.5 預設 effort 是 `medium`，Sonnet 5.5 預設 `high`；adaptive thinking 的 token 算在 output 裡計費（Anthropic SDK skill 文件，VERIFIED）。**抽取或分類這類工作要明確設 `effort: "low"` 來省 output**

### 1.2 OpenAI（來源：developers.openai.com/api/docs/pricing，VERIFIED；短 context，Standard tier）

| 模型 | Input | Cached | Output | Batch in / out |
|---|---|---|---|---|
| gpt-6.2-astra | $8.00 | $0.40 | $40.00 | $4.00 / $20.00 |
| gpt-6.2-sol | $2.00 | $0.10 | $10.00 | $1.00 / $5.00 |
| gpt-6.1-terra | $1.00 | $0.05 | $5.00 | $0.50 / $2.50 |
| gpt-6-luna | $0.10 | $0.01 | $0.50 | $0.05 / $0.25 |
| gpt-5.4-mini | $0.75 | $0.075 | $4.50 | $0.375 / $2.25 |
| gpt-5-nano | $0.05 | $0.005 | $0.40 | $0.025 / $0.20 |

- Embeddings：`text-embedding-3-small` $0.02 / 1M；`-3-large` $0.13 / 1M
- Web search 工具 $10 / 1k calls（preview 版 $25 / 1k）
- Image（GPT-Image-2.5、2.6）：image output $30 / 1M tokens；舊的 GPT-Image-2 每張 $0.005–$0.211（見 IMAGE_GENERATION_RESEARCH）
- 這份表有一個整理上的限制：fetch 摘要把「luna」歸到 mini/nano 類，是依照價格推測的，**OpenAI 頁面本身沒有這樣分類**

### 1.3 Google Gemini（來源：aistudio.google.com/docs/pricing，VERIFIED）

| 模型 | 免費層 | Input | Output | Batch in / out |
|---|---|---|---|---|
| gemini-3.8-flash | 有 | $0.75（**2027-01-01 起 $1.50**） | $3.75（**2027-01-01 起 $7.50**） | $0.375 / $1.875（2027 年起加倍） |
| gemini-3.5-flash-lite | 有 | $0.30 | $2.50 | $0.15 / $1.25 |
| gemini-3.1-flash-lite | 有 | $0.25 | $1.50 | $0.125 / $0.75 |
| gemini-2.5-flash-lite | 有 | $0.10 | $0.40 | $0.05 / $0.20 |
| gemini-3.1-pro-preview | 沒有 | $2.00（≤ 200k） | $12.00 | $1.00 / $6.00 |
| gemini-4-carbon | 沒有 | $4.00 | $20.00 | $2.00 / $10.00 |
| gemini-embedding-2 | 有 | 文字 $0.20 | — | $0.10 |

- **免費層的資料會被用來改善 Google 產品**（pricing 頁上每個有免費層的模型都標了「Used to improve our products: Yes」）。所以**免費層只能送公開資料**（公開 JD、公開網頁），不能送 `personal` 或 `confidential` 資料
- 免費層的 RPM、TPM、RPD：官方 rate-limit 頁只寫「到 AI Studio 看」，**UNKNOWN**
- Grounding with Google Search：每月 5,000 次免費（共用），之後 $14 / 1k
- Imagen 已經從 pricing 頁移除；Gemini image 每張 $0.0336–$0.24（見 IMAGE_GENERATION_RESEARCH）

### 1.4 Embeddings（VERIFIED）

| 選項 | 價格 | 免費 |
|---|---|---|
| Voyage voyage-4-lite / 4 / 4-large | $0.02 / $0.06 / $0.12 每 1M | **每個帳號前 200M tokens 免費** |
| OpenAI text-embedding-3-small | $0.02 / 1M | — |
| Ollama 本地（nomic-embed-text、bge-m3、embeddinggemma 等） | $0 | — |

### 1.5 Search API（VERIFIED，除非另外註記）

| API | 免費 | 付費 |
|---|---|---|
| Brave Search | 每月 $5 credits（頁首另寫「最多 $20」，兩處矛盾） | $5 / 1k |
| Tavily | 每月 1,000 credits | $0.008 / credit；Project $30/月 4,000 credits |
| Exa | 每月 $10 credits | Lite $4 / 1k、Auto $7 / 1k、Contents $1 / 1k pages |
| Serper | 註冊送 2,500 次 | $1.00–$0.30 / 1k（credit pack，6 個月到期） |
| SerpAPI | 每月 250 次 | $25 / 1k 起 |
| Perplexity Search API | UNKNOWN | $5 / 1k（fast 模式 $1 / 1k） |
| Jina Reader | 不用 key 20 RPM；新 key 送 10M tokens | 單價 UNKNOWN |
| Bing API | **2025-08-11 已退役** | — |
| Google Custom Search JSON | **不收新客戶，2027-01-01 停止服務** | — |

### 1.6 圖片生成：見 IMAGE_GENERATION_RESEARCH §3。每張約 $0.005（GPT-Image-2 low）到 $0.24（Nano Banana Pro 4K）

### 1.7 LinkedIn Premium（官方頁，**美國／USD 標價**；其他地區價格不同，頁面註明可能不含 VAT/GST）

| 方案 | 月繳 | 年繳 | 來源 | 狀態 |
|---|---|---|---|---|
| Premium Career | US$39.99 | US$239.88（約每月 $19.99） | premium.linkedin.com/career-features | VERIFIED |
| Premium Business | US$69.99 | US$539.88 | premium.linkedin.com/business-features（搜尋摘要） | PARTIALLY VERIFIED |
| Sales Navigator Core | US$119.99 | US$1,079.88 | business.linkedin.com/sell/sales-navigator/compare-plans | VERIFIED |
| Sales Navigator Advanced | US$159.99 | US$1,799.88 | 同上 | VERIFIED |

其他幣別（Premium Career）：GBP £29.99/月；EUR 頁面寫 €29,98/月、€179,88/年，月繳和年繳的比例不合理，可能是頁面錯字；台灣（TWD）**UNKNOWN**，要登入後才看得到。功能比較見 [`LINKEDIN_FREE_PREMIUM_COMPARISON.md`](LINKEDIN_FREE_PREMIUM_COMPARISON.md)。**這些都不是工具本身的必要成本**，下面另外列為選配。

### 1.8 Hosting / DB / 網域

| 項目 | 價格 | 狀態 |
|---|---|---|
| 本機（Windows + Task Scheduler） | **$0**（只有電費） | — |
| Fly.io | 新帳號是 Free plan：**$1 credit（不用信用卡），加卡後每月 $5 usage**，最多 3 台 Machine；`shared-cpu-1x` 256MB **$2.19/月**（iad/ewr）；outbound 流量 $0.02/GB | VERIFIED（docs.fly.io） |
| Hetzner Cloud cost-optimized | CX23（2 vCPU、4 GB、40 GB）€5.99/月（不含 VAT）；**2026-12-06 所有 CX/CAX 方案都標示「currently unavailable」** | VERIFIED |
| Render 免費 web service | 閒置 15 分鐘就休眠，喚醒約 1 分鐘；第三方說每月 750 instance hours | PARTIALLY VERIFIED（Render docs 搜尋摘要） |
| MongoDB Atlas Free cluster | $0；0.5 GB、100 ops/s、閒置 30 天自動暫停 | VERIFIED |
| MongoDB Atlas Flex | 每月 $8–$26（依 ops/s）；5 GB 上限 | PARTIALLY VERIFIED（搜尋摘要） |
| 網域 | 每年約 $10–$15（**EST**，依 TLD 而定，沒查官方價） | UNVERIFIED |

---

## 2. 用量模型（假設，每月以 4.33 週計算）

| # | 工作 | 每月量 | Token 假設（每單位） | 每月 token |
|---|---|---|---|---|
| W1 | JD ingest 和欄位抽取 | 200 筆/天 × 30 = **6,000 筆 JD** | input 2,000（JD 1,500 + 指令 500）、output 300（JSON） | in 12.0M、out 1.8M |
| W2 | JD 和 profile 的匹配評分 | 規則初篩後剩 20% = **1,200 筆** | input 3,500（profile 2,000 + JD 1,500）、output 300 | in 4.2M、out 0.36M |
| W3 | Research：逐一摘要來源 | 3 篇/週 × 10 個來源 = **130 頁** | input 4,000（清理後的全文）、output 500 | in 0.52M、out 0.065M |
| W4 | 貼文草稿、修訂 2 輪、fact-check | **13 篇** | 每篇合計 input 71k（草稿 15k + 2 輪修訂各 18k + fact-check 20k）、output 8k | in 0.92M、out 0.10M |
| W5 | 客製化應徵（履歷、cover letter）和真實性檢查 | 10 份/週 = **43 份** | input 27k（JD + KB 證據 12k + 檢查 15k）、output 4k | in 1.16M、out 0.17M |
| W6 | 面試練習（文字） | 2 小時/週 ≈ 8.7 小時，30 回合/小時 = **260 回合** | 每回合 input 8k（80% cache hit、20% cache write）、output 400 | in 2.08M、out 0.10M |
| W7 | Embeddings | JD 6,000 × 1.5k + KB/research 約 1M | — | **約 10M tokens** |
| W8 | Search | 13 篇 × 約 5 次查詢 = **約 65 次**；抓取 130 頁 | — | — |
| W9 | 圖片 | 每篇 1–2 張程式化圖；Option C 每篇另加 1 張 AI 封面（含重生，最多 3 張） | — | — |

以上 token 數都是 **EST**。thinking token 和 tokenizer 差異都用 **+30% 預備金**涵蓋。

---

## 3. 三個方案的月成本

### Option A：Free / Minimal

- LLM：**Ollama 本地**處理 W1、W2（JD 抽取和評分）、W5（含個人資料的客製化）、W6（面試）；**Gemini 免費層**（例如 gemini-3.5-flash-lite 或 3.8-flash）**只處理公開資料**：W3 來源摘要、W4 貼文草稿（前提是草稿內容只引用 KB 裡標記為「可公開」的 verified 紀錄）
- Search：Brave 每月 $5 免費 credits（65 次約 $0.33）、Tavily 每月 1,000 免費 credits、Jina Reader 不用 key
- 職缺來源：keyless 的 ATS 公開 API（Greenhouse、Lever、Ashby，見 job_source_probe）
- Embeddings：Ollama 本地；Vector：FTS5（必要時加 sqlite-vec）
- 圖片：Pillow、matplotlib、SVG
- **每月成本：$0**（電費另計；Ollama 吞吐量取決於本機 GPU，**UNKNOWN**）

### Option B：Balanced（建議起步方案）

| 項目 | 模型或服務 | 每月成本 |
|---|---|---|
| W1 JD 抽取 | Haiku 5.5 **Batch**（$0.05/$0.25），effort low | $1.05（EST） |
| W2 JD 評分 | Haiku 5.5 Batch | $0.30（EST） |
| W3 來源摘要 | Haiku 5.5 | $0.08（EST） |
| W4 貼文草稿和 fact-check | Sonnet 5.5（沒算 cache 折扣，屬於保守估計） | $2.89（EST） |
| W5 客製化和真實性檢查 | Sonnet 5.5 | $4.04（EST） |
| W6 面試 | Sonnet 5.5，prompt caching（hit $0.10、write $2.50） | $2.25（EST） |
| LLM 小計 | | $10.61 |
| **+30% 預備金**（thinking token、tokenizer、重試） | | **$13.79** |
| Search | Brave 和 Tavily 免費額度內 | $0 |
| Embeddings | Voyage 200M 免費額度內，或 OpenAI small（10M × $0.02 = $0.20） | $0–$0.20 |
| 圖片 | 只用程式化產生 | $0 |
| Hosting | 本機 | $0 |
| **合計** | | **約 $14 / 月（EST）** |

替代組合（同樣是 Balanced 等級，EST）：W1+W2 改用 gpt-6-luna batch，約 $1.35，和 Haiku 5.5 一樣；改用 gemini-3.5-flash-lite batch 約 $5.13；gemini-3.8-flash 在 2027-01-01 漲價後更貴。

### Option C：Advanced

| 項目 | 模型或服務 | 每月成本 |
|---|---|---|
| W1 JD 抽取 | Haiku 5.5 Batch（抽取工作用頂級模型是浪費） | $1.05（EST） |
| W2 JD 評分 | Sonnet 5.5 Batch | $6.00（EST） |
| W3 來源摘要（來源數加倍到 20 個） | Sonnet 5.5 | $3.38（EST） |
| W4 貼文和 fact-check | Opus 5.5 | $5.77（EST） |
| W5 客製化和真實性檢查 | Opus 5.5 | $8.08（EST） |
| W6 面試 | Opus 5.5，caching | $4.49（EST） |
| LLM 小計 / **+30%** | | $28.78 / **$37.41** |
| Search（付費 PAYG：Exa Auto 約 130 次 + contents 260 頁，再加 Anthropic web search 備用） | | 約 $3（EST） |
| AI 封面圖（最多 39 張，$0.034–$0.165/張） | | 約 $1.3–$6.5 → 取 $5（EST） |
| 小型 VPS（Fly.io shared-cpu-1x $2.19 + volume 和流量） | | 約 $5（EST；volume 單價沒查） |
| 網域 | | 約 $1（EST） |
| **合計** | | **約 $51 / 月（EST）** |

如果把 Fable 5.2 用在 W4/W5（$8/$40），這兩項大約會變成兩倍（約 +$14，EST）。

### 選配：LinkedIn Premium（不屬於工具成本，美國價）

- Premium Career：+$39.99/月，或年繳 $239.88（約 $19.99/月）
- 也就是說，**Premium Career 一項就比 Option B 的全部 AI 成本貴大約 1.4–2.9 倍**。值不值得買，要看 LINKEDIN_FREE_PREMIUM_COMPARISON 的功能評估

---

## 4. 方案比較

| 面向 | A：Free / Minimal | B：Balanced | C：Advanced |
|---|---|---|---|
| **月成本** | **$0** | **約 $14（EST）** | **約 $51（EST）**，加 Premium Career 約 $91 |
| 功能覆蓋率（EST，以 MVP 功能清單計：research、草稿、fact-check、JD 抽取、匹配、客製化、面試、圖片） | 約 70%：全部功能都有，但長文英文寫作和 fact-check 品質是最大風險；免費層的限額未知，可能卡住每日批次 | 約 95%：只少 AI 封面和雲端常駐 | 100% |
| 限制 | 免費層資料會被拿去改善產品，所以個人資料一律要走本地；Ollama 速度取決於硬體；免費層限額 UNKNOWN；Brave 免費額度的金額說法互相矛盾 | Claude API 沒有免費層，要先儲值 $5；Batch 結果是非同步的（通常幾小時內回來，SLA 沒查），JD 匹配不是即時 | 成本是 B 的約 3.7 倍；VPS 需要額外維護和資安處理；資料離開本機的範圍最大 |
| UX | 慢（本地推論）；品質不穩定時要多改幾輪 | 好：寫作品質高，JD 每天批次處理 | 最好：最高品質，可以從手機存取（VPS） |
| 維護 | 要管模型下載和版本、GPU 驅動 | 低：只有 API key 和成本監控 | 中高：VPS 更新、備份、TLS、對外暴露的攻擊面 |
| 擴充性 | 受本機 GPU 限制 | 用量增加 10 倍約 $140/月（線性，EST） | 同左，再加 VPS 升級 |
| 主要風險 | 品質不足導致貼文出錯（違反 truthfulness 原則）；免費層條款變動 | 價格變動（例：Gemini 3.8 Flash 2027-01-01 漲一倍，說明價格隨時可能變）；provider 停機 | 成本失控（要設每日上限）；VPS 被入侵；資料出境 |

---

## 5. 省錢槓桿（依 Anthropic 官方文件，VERIFIED）

1. **Batch API 打五折**：W1、W2 這種不急的工作一律走 batch
2. **Prompt caching**：固定的 system prompt、profile、KB 摘要放在前面加 `cache_control`；Sonnet 5.5 和 Opus 5.5 的 cache hit 只要 0.05 倍 input 價。5 分鐘 cache 讀 1 次就回本，1 小時 cache 讀 2 次就回本
3. **Effort 控制**：抽取和分類用 `low`；寫作用 `medium` 或 `high`。先量測品質再調高
4. **規則初篩**：W2 只對規則篩完剩下的 20% 做 LLM 評分；去重（同職缺跨來源）可以再減少 W1
5. **成本上限**：`llm_calls` 表累計，超過每日或每月上限時，pipeline 停在 `budget_exceeded` 狀態等人處理

## 6. 建議

從 **Option B** 起步（約 $14/月，EST）：品質和成本比最好，也符合「`personal` 資料只送付費 API 或本地」的規則。**A 的元件**（Ollama 本地抽取、FTS5、程式化圖片）可以做成 B 的 fallback，以及測試和離線開發用。**C** 等 B 跑 1–2 個月、有實際用量和品質數據之後再評估，VPS 部分要另外討論範圍（雲端部署不在 V1 範圍）。
