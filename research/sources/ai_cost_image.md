# Sources：AI Workflow、Cost、Image Research

對應文件：[`AI_WORKFLOW_EVALUATION.md`](../../docs/research/AI_WORKFLOW_EVALUATION.md)、[`IMAGE_GENERATION_RESEARCH.md`](../../docs/research/IMAGE_GENERATION_RESEARCH.md)、[`COST_ANALYSIS.md`](../../docs/research/COST_ANALYSIS.md)。

Type 說明：`official`（第一方 docs、pricing、terms）、`official-code`（第一方 repo 或套件 registry）、`secondary`（媒體、廠商 blog、第三方指南）、`local`（本機 probe）。標「fetched」的是直接讀過頁面內容；標「search」的只看過搜尋結果摘要。

| URL | Type | Accessed | Supports |
|---|---|---|---|
| https://platform.claude.com/docs/en/about-claude/pricing | official (fetched) | 2026-12-06 | Claude Fable 5.2 / Opus 5.5 / Sonnet 5.5 / Haiku 5.5 價格、cache 倍率、Batch 50%、web search $10/1k、web fetch 免費、沒有免費層、最低儲值 $5、新 tokenizer 約 +30% |
| Anthropic claude-api skill（Claude Code 內建，cached 2026-11-03） | official (docs bundle) | 2026-12-06 | `output_config.format` structured outputs、Opus/Sonnet 5.5 不支援強制 tool_choice、effort 預設值、mid-conversation system message |
| https://developers.openai.com/api/docs/pricing.md | official (fetched) | 2026-12-06 | OpenAI 文字模型、embeddings（3-small $0.02、3-large $0.13）、image token 價、web search 工具價 |
| https://developers.openai.com/api/docs/guides/image-generation | official (fetched) | 2026-12-06 | GPT-Image-2.5/2.6 模型、尺寸限制、GPT-Image-2 和 GPT Image 1 每張歷史價格 |
| https://openai.com/policies/service-terms/ | official (fetched) | 2026-12-06 | Service Terms 沒有完整的 output 所有權條文；公開分享圖片的授權 |
| https://aistudio.google.com/docs/pricing（ai.google.dev 已轉址到這裡） | official (fetched) | 2026-12-06 | Gemini 各模型價格、免費層、「Used to improve our products」、gemini-3.8-flash 2027-01-01 漲價、embedding、image 每張價格、Search grounding 5,000 次免費後 $14/1k |
| https://aistudio.google.com/docs/rate-limits.md.txt | official (fetched) | 2026-12-06 | 免費層 RPM/RPD 只能在 AI Studio 看（UNKNOWN） |
| https://ai.google.dev/gemini-api/docs/structured-output | official (search) | 2026-12-06 | `response_json_schema`、Pydantic；Vertex 用 `response_schema` |
| https://ai.google.dev/gemini-api/docs/deprecations | official (search) | 2026-12-06 | imagen-4.0-generate-001 在 2026-08-17 關閉（摘要） |
| https://firebase.google.com/docs/ai-logic/imagen-models-migration | official (search) | 2026-12-06 | Imagen 在 2026-06-24 關閉（和上一列衝突） |
| https://pypi.org/pypi/{pkg}/json（langgraph、crewai、ag2、agent-framework、pydantic-ai、openai-agents、claude-agent-sdk、instructor、dspy、temporalio、prefect、dagster、litellm、anthropic、openai、google-genai、ollama、sentence-transformers、sqlite-vec、chromadb、lancedb、pymongo、tavily-python、exa-py、pillow、matplotlib、graphviz、diagrams、playwright） | official-code (API) | 2026-12-06 | 最新版本、上傳日期、license、近 12 個月 release 數 |
| https://api.github.com/repos/{owner}/{repo}（rsms/inter、IBM/plex、JetBrains/JetBrainsMono、langchain-ai/langgraph、crewAIInc/crewAI、microsoft/agent-framework、microsoft/autogen、n8n-io/n8n、mermaid-js/mermaid、plantuml/plantuml、yuzutech/kroki、asg017/sqlite-vec、BerriAI/litellm、mingrammer/diagrams） | official-code (API) | 2026-12-06 | SPDX license、archived 狀態、最後 push 時間；字型 OFL-1.1 |
| `pip install --dry-run --report`（本機） | local | 2026-12-06 | 各框架的依賴數 |
| https://docs.langchain.com/oss/python/langgraph/interrupts | official (fetched) | 2026-12-06 | `interrupt()`、checkpointer、thread_id、`Command(resume)`；恢復時 node 從頭重跑，副作用要 idempotent |
| https://github.com/microsoft/autogen | official-code (search + API) | 2026-12-06 | maintenance mode、archived=true |
| https://devblogs.microsoft.com/agent-framework/microsoft-agent-framework-version-1-0/ | official (search) | 2026-12-06 | Agent Framework 1.0 GA，2026-04-03 |
| https://github.com/n8n-io/n8n/blob/master/LICENSE.md | official-code (fetched) | 2026-12-06 | Sustainable Use License：internal business 或 personal use；`.ee` 檔另外授權 |
| https://docs.n8n.io/hosting/installation/npm/ | official (fetched) | 2026-12-06 | Node 20.19–24.x（和 npm engines 的 ≥24 不一致） |
| `npm view n8n`、`npm view @mermaid-js/mermaid-cli`（本機） | official-code (registry) | 2026-12-06 | n8n 2.50.7 engines node ≥ 24；mermaid-cli 12.2.0 peerDependency puppeteer ^25 |
| https://docs.litellm.ai/blog/security-update-march-2026 | official (fetched) | 2026-12-06 | litellm 1.82.7/1.82.8 被入侵（2026-03-24）、Trivy、v1.83.0 |
| https://mend.io/blog/litellm-1-107-0-compromised | secondary (fetched) | 2026-12-06 | litellm 1.107.0 被入侵（2026-10-21），約 1 小時 45 分後被隔離 |
| https://www.bleepingcomputer.com/news/security/popular-litellm-pypi-package-compromised-in-teampcp-supply-chain-attack | secondary (search) | 2026-12-06 | 3 月事件的佐證報導 |
| https://docs.ollama.com/windows | official (fetched) | 2026-12-06 | Windows 10 22H2 以上、不需要 admin、GPU 驅動要求、localhost:11434 |
| https://docs.ollama.com/capabilities/structured-outputs | official (fetched) | 2026-12-06 | `format` 支援 JSON Schema；Ollama cloud 不支援 |
| https://ollama.com/search?c=tools | official (fetched) | 2026-12-06 | 工具支援模型列表和 pull 數（當天快照） |
| https://ollama.com/search?c=embedding | official (fetched) | 2026-12-06 | 本地 embedding 模型列表 |
| https://github.com/asg017/sqlite-vec | official-code (fetched) | 2026-12-06 | pre-v1 警告、可在 Windows 執行、metadata 欄位 |
| research/benchmarks/vector_search_probe.md | local | 2026-12-06 | sqlite-vec Windows wheel 可載入、5k×384 KNN 1.4 ms、FTS5 已啟用 |
| https://www.mongodb.com/products/updates/now-ga-mongodb-search-and-vector-search-for-community-edition/ | official (fetched) | 2026-12-06 | Community Search/Vector Search 在 2026-06-30 GA；mongot 用 SSPL |
| https://www.mongodb.com/docs/search/self-managed/current/deployment/compatibility-requirements/ | official (search) | 2026-12-06 | mongot 只有 Linux；WSL 不支援 |
| https://www.mongodb.com/docs/atlas/cli/current/atlas-cli-deploy-local/ | official (fetched) | 2026-12-06 | atlas local 需要 Docker Desktop 4.31 以上；可用 Search 和 Vector Search |
| https://www.mongodb.com/docs/atlas/reference/free-shared-limitations.md | official (fetched) | 2026-12-06 | Free cluster 0.5 GB、100 ops/s、閒置 30 天暫停 |
| https://www.mongodb.com/docs/atlas/atlas-vector-search/deployment-options/ | official (fetched) | 2026-12-06 | Flex 和 dedicated 用於測試；Free 列在 local deployment 欄位 |
| https://www.mongodb.com/docs/atlas/billing/atlas-flex-costs/ | official (search) | 2026-12-06 | Flex 每月 $8–$26、5 GB |
| https://docs.voyageai.com/docs/pricing | official (fetched) | 2026-12-06 | voyage-4 系列價格、200M 免費 tokens |
| https://www.tavily.com/pricing | official (fetched) | 2026-12-06 | 每月 1,000 credits、PAYG $0.008、Project $30 |
| https://docs.tavily.com/documentation/api-credits | official (fetched) | 2026-12-06 | 每種請求消耗的 credit 數 |
| https://www.tavily.com/terms | official (fetched) | 2026-12-06 | internal use；Tavily 可保留 input 和 output；沒有明文禁止儲存 |
| https://brave.com/search/api/ | official (fetched) | 2026-12-06 | $5/1k、每月 $5 免費 credits（頁首另寫最多 $20，矛盾）；儲存權需要 custom plan |
| https://api-dashboard.search.brave.com/terms-of-service | official (search) | 2026-12-06 | 不得儲存、快取或建立結果資料庫（2026-02-11 版） |
| https://exa.ai/pricing | official (fetched) | 2026-12-06 | 每月 $10 credits；各種搜尋和 contents 價格 |
| https://serper.dev/ | official (fetched) | 2026-12-06 | 註冊送 2,500 次；credit pack 價格；6 個月到期 |
| https://serpapi.com/pricing | official (fetched) | 2026-12-06 | 每月 250 次免費；付費方案；Legal Shield |
| https://docs.perplexity.ai/getting-started/pricing | official (fetched) | 2026-12-06 | Search API $5/1k（fast $1/1k）；Sonar 區段沒抓到 |
| https://www.cloudzero.com/blog/perplexity-api-pricing/ | secondary (search) | 2026-12-06 | Sonar token 價和 request fee（UNVERIFIED） |
| https://jina.ai/reader/ | official (fetched) | 2026-12-06 | 不用 key 20 RPM、免費 key 500 RPM、送 10M tokens |
| https://learn.microsoft.com/en-us/lifecycle/announcements/bing-search-api-retirement | official (search) | 2026-12-06 | Bing Search API 在 2025-08-11 退役 |
| https://developers.google.com/custom-search/v1/overview | official (search) | 2026-12-06 | 不收新客戶；2027-01-01 停止服務 |
| https://genai.owasp.org/llm-top-10/ | official (fetched) | 2026-12-06 | OWASP LLM Top 10 2025 條目 |
| https://simonwillison.net/2025/Apr/11/camel/ | secondary (fetched) | 2026-12-06 | Dual LLM pattern 和 CaMeL（arXiv:2503.18813） |
| https://www.anthropic.com/research/prompt-injection-defenses | official (search) | 2026-12-06 | browser agent 攻擊成功率約 1%、分層防禦 |
| https://www.anthropic.com/research/trustworthy-agents | official (search) | 2026-12-06 | 單一層防禦不夠 |
| https://developers.openai.com/api/docs/guides/agent-builder-safety | official (search) | 2026-12-06 | untrusted 內容不要放 developer message、用 structured outputs、Agent Builder 已於 2026-11-30 下架 |
| https://openai.com/index/designing-agents-to-resist-prompt-injection/ | official (search) | 2026-12-06 | 限制攻擊成功後的影響範圍 |
| https://openai.com/index/ai-agent-link-safety | official (search) | 2026-12-06 | 精確 URL 檢查 |
| https://www.linkedin.com/help/linkedin/answer/a563309 | official (fetched) | 2026-12-06 | link 貼文 1.91:1（1200×627）、寬度 > 200 px、PNG/JPEG 3 MB（Page 段落） |
| https://www.linkedin.com/help/linkedin/answer/a518909 | official (fetched) | 2026-12-06 | Document 貼文 100 MB、300 頁、支援格式、限制 |
| https://www.ayrshare.com/media-guidelines/linkedin | secondary (search) | 2026-12-06 | 1080×1080、5 MB 等第三方建議 |
| https://www.heyorca.com/blog/linkedin-social-media-specs-best-practices-2026 | secondary (search) | 2026-12-06 | 多圖每張 10 MB、1:1 |
| https://premium.linkedin.com/career-features | official (fetched) | 2026-12-06 | Premium Career US$39.99/月、$239.88/年，以及其他幣別 |
| https://premium.linkedin.com/business-features | official (search) | 2026-12-06 | Premium Business US$69.99/月、$539.88/年 |
| https://business.linkedin.com/sell/sales-navigator/compare-plans | official (fetched) | 2026-12-06 | Sales Navigator Core 和 Advanced 價格（多幣別） |
| https://docs.fly.io/about/pricing | official (fetched) | 2026-12-06 | Free plan $1 credit、加卡後每月 $5、shared-cpu-1x 256MB $2.19 |
| https://www.hetzner.com/cloud/cost-optimized | official (fetched) | 2026-12-06 | CX23 €5.99；全部標示 unavailable |
| https://docs.render.com/free | official (search) | 2026-12-06 | 閒置 15 分鐘休眠、喚醒約 1 分鐘 |
| https://docs.stability.ai/pricing | official (fetched) | 2026-12-06 | 各服務 credits/張、1 credit = $0.01、新帳號送 25 credits |
| https://docs.bfl.ai/quick_start/pricing | official (fetched) | 2026-12-06 | 1 credit = $0.01；價格欄位沒顯示（UNKNOWN） |
| https://fal.ai/pricing | official (fetched) | 2026-12-06 | FLUX 各模型每張或每 MP 價格 |
| https://www.myarchitectai.com/blog/midjourney-apis | secondary (search) | 2026-12-06 | Midjourney 沒有官方 API、ToS 禁止自動化 |
| https://kroki.io/ | official (fetched) | 2026-12-06 | 支援的圖表類型、免費公共服務、MIT、可自架 |
| https://d2lang.com/tour/install | official (fetched) | 2026-12-06 | Windows user-scope MSI 不需要 admin |
| research/benchmarks/visual_tooling_probe.md | local | 2026-12-06 | dot、java 不存在；node v24.22.3；Pillow 和 matplotlib 渲染時間 |
