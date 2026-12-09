# Round-4 測試貼文（MongoDB × AI，英文原文＋繁中對照）

> **全部是未經核准的測試草稿，從未發布。** 由 `claude_cli`（Claude Code CLI，`claude-sonnet-5-5`）只用公開來源產生；2026-12-09。
> 「交叉查核」是同一模型家族的 LLM 輔助檢查，**不是獨立查證**；決定性的檢查是：引述逐字比對（brief）、引用解析、無引用的數字/版本句、原創性（5-gram + 句級改寫率）、經驗宣稱、機密掃描、圖文一致（`copilot/content/quality.py`）。人工審閱仍是發布前的必要步驟。

| 貼文 | 來源 | 獨立組織（依來源 URL 重算）| 主張（保留/剔除） | LLM 交叉查核 | 自動審查 | 未通過原因 | 圖 | 成本 US$ | 秒 | 自動修訂 |
|---|---|---|---|---|---|---|---|---|---|---|
| [001-mongodb-atlas-vector-search-hybrid-search-for-rag](001-mongodb-atlas-vector-search-hybrid-search-for-rag/post.md) | 4 | 2（MongoDB, arXiv authors） | 22/0 | supported 13, opinion_or_framing 2 | ✅ | — | ✅ | 0.165 | 84 | 0 |
| [002-mongodb-mcp-server-for-ai-agents](002-mongodb-mcp-server-for-ai-agents/post.md) | 4 | 1（MongoDB） ⚠️ 來源不足獨立 | 17/0 | opinion_or_framing 4, supported 6, partially_supported 2 | ✅ | — | ✅ | 0.149 | 83 | 0 |
| [003-embedding-models-and-reranking-with-voyage-ai-in-mongodb-atl](003-embedding-models-and-reranking-with-voyage-ai-in-mongodb-atl/post.md) | 4 | 2（MongoDB, arXiv authors） | 19/0 | opinion_or_framing 4, supported 8, partially_supported 1 | ✅ | — | ✅ | 0.141 | 109 | 2 |
| [004-mongodb-change-streams-resume-tokens](004-mongodb-change-streams-resume-tokens/post.md) | 4 | 1（MongoDB） ⚠️ 來源不足獨立 | 16/0 | partially_supported 3, supported 9, opinion_or_framing 1, unsupported 1 | ❌ | facts: uncited_risky_sentence | ✅ | 0.363 | 243 | 3 |
| [005-langchain-mongodb-atlas-vector-store-retriever](005-langchain-mongodb-atlas-vector-store-retriever/post.md) | 2 | 1（MongoDB） ⚠️ 來源不足獨立 | 10/0 | partially_supported 3, supported 8, opinion_or_framing 7 | ✅ | — | ✅ | 0.178 | 141 | 2 |
| [006-agent-memory-with-mongodb-for-llm-agents](006-agent-memory-with-mongodb-for-llm-agents/post.md) | 4 | 2（MongoDB, arXiv authors） | 27/0 | opinion_or_framing 4, supported 9, partially_supported 1 | ✅ | — | ✅ | 0.164 | 96 | 0 |

合計成本 US$1.161（含重跑與修訂）；每月上限 US$5（EgressGate）。

每個資料夾：`post.md`（英文稿＋hashtags＋繁中對照）、`sources.json`（URL、抓取時間、探索紀錄與獨立性判斷）、`brief.json`（每條主張＋逐字引述）、`checks.json`（審查、品質評分、LLM 交叉查核、每步耗時與成本）、`diagram.dsl.txt` / `diagram.svg` / `diagram.png`（可驗證的技術圖，alt text 在貼文 extras）。

重現：`.venv\Scripts\python -m copilot.cli content generate "<topic>" --export-dir docs	est_articles`（或 Web：內容 → 自動選題 → 一鍵產生）。
