# Claude Code Headless / Agent SDK / LLM Provider 研究

> 存取日期：2026-12-07｜範圍：單人、本機 FastAPI（Windows）個人職涯助理
> 標記說明：**UNVERIFIED** = 未能在官方來源逐字確認；**解讀** = 依官方文字所做的推論，非官方明文。
> 本文件為 AI 輔助研究草稿，使用前需人工審閱；非法律意見。

## 1. 結論摘要（TL;DR）

| 問題 | 結論 |
|---|---|
| 可否在個人本機 script 以 `claude -p` 呼叫 Claude Code？ | 技術上可行，官方有完整文件（`-p`、`--output-format json`、`claude setup-token` 用於 "CI pipelines and scripts"）。 |
| 以 Pro/Max 訂閱登入跑 headless 是否被允許？ | **解讀：對「自己本人、未修改的 Claude Code binary、自己的訂閱、自己用」屬允許範圍**；官方禁止的是「第三方開發者把 claude.ai 登入提供給自己的使用者，或代替使用者路由 Free/Pro/Max 憑證」。但額度假設為 "ordinary, individual usage"。 |
| Agent SDK（Python）用訂閱登入？ | 官方建議 **使用 API key**：開發 "products or services ... including those using the Agent SDK" 應用 API key。個人工具屬灰色地帶 → 建議 Agent SDK 一律用 API key。 |
| Team/Enterprise 訂閱？ | 適用 Commercial Terms。**注意：公司 Team 帳號的對話屬公司資產**，不應拿來跑個人求職資料（見 §6）。 |
| 隱私規則下的建議 | research brief → Claude（公開資訊）；post draft → Claude（去識別化後）；cover letter → **Ollama 本機**（含個人履歷資料）。 |

## 2. Claude Code 非互動（headless）模式

來源：<https://code.claude.com/docs/en/headless>、<https://code.claude.com/docs/en/cli-reference>（2026-12-07）

### 2.1 主要旗標

| 旗標 | 官方說明（摘錄） |
|---|---|
| `-p` / `--print` | 非互動執行後結束。 |
| `--output-format text\|json\|stream-json` | `json`：含 result、session ID 與 metadata；`stream-json`：NDJSON 串流（需搭配 `--verbose`）。 |
| `--json-schema '<schema>'` | 以 JSON Schema 驗證輸出，結果在 `structured_output` 欄位（print mode only）。 |
| `--max-turns N` | "Limit the number of agentic turns (print mode only). No limit by default." |
| `--max-budget-usd X` | 依「client-side cost estimate」達上限即停止（print mode only）。 |
| `--tools "Read,Edit"` | **限制可用的 built-in tools**；`""` 停用全部，`"default"` 為預設集合。 |
| `--allowedTools` | 免詢問即可執行的工具（permission rule 語法，如 `Bash(git diff *)`）。**不會**限制可用工具，限制請用 `--tools`。 |
| `--disallowedTools` | Deny rules；裸名稱如 `"Edit"` 會把工具從 context 移除，`"*"` 移除全部。 |
| `--permission-mode` | `default`(=`manual`)、`acceptEdits`、`plan`、`auto`、`dontAsk`、`bypassPermissions`。 |
| `--permission-prompts none` | 無人值守時，任何需要詢問的呼叫直接拒絕（需 v2.1.259+）。 |
| `--model` | alias（`sonnet`、`opus`、`haiku`、`fable`）或完整 model 名稱。 |
| `--system-prompt` / `--append-system-prompt` | 前者取代整個預設 system prompt；後者附加於預設之後。另有 `--system-prompt-file`、`--append-system-prompt-file`。 |
| `--bare` | 跳過 hooks、skills、MCP、CLAUDE.md 自動載入，啟動較快。**bare mode 不讀 OAuth/keychain，也不讀 `CLAUDE_CODE_OAUTH_TOKEN`，必須用 `ANTHROPIC_API_KEY`**。 |
| `--no-session-persistence` | 不把 session 寫入磁碟（print mode only）。 |
| `--fallback-model` | 主模型 overloaded/不可用時的備援清單。 |

本專案建議的「純文字生成」最小權限呼叫：

```powershell
claude -p "<prompt>" --output-format json --tools "" --max-turns 1 `
  --permission-mode dontAsk --no-session-persistence --model sonnet `
  --system-prompt "You are a writing assistant. Output Markdown only."
```

`--tools ""` 讓 Claude 無法讀寫檔案或執行指令，只做文字生成，最符合「不讓 LLM 自動動作」原則。

### 2.2 JSON 結果欄位

官方 Python `ResultMessage` 欄位（<https://code.claude.com/docs/en/agent-sdk/python>）；CLI `--output-format json` 的結果對應同一個 result message：

`subtype`、`duration_ms`、`duration_api_ms`、`is_error`、`num_turns`、`session_id`、`stop_reason`、`total_cost_usd`、`usage`、`result`、`structured_output`、`model_usage`、`permission_denials`、`errors`、`api_error_status`、`uuid`、`terminal_reason`…

- `subtype`：`success`、`error_during_execution`、`error_max_turns`、`error_max_budget_usd`、`error_max_structured_output_retries`。`error_*` 時 `is_error=True` 且 `result` 為 `None`。
- `total_cost_usd`：官方說明為 **client-side estimate**，可能與實際帳單不同；用訂閱登入時僅供參考（**解讀**：訂閱用量不按此金額計費）。
- CLI JSON 輸出的頂層欄位是否與 SDK dataclass 完全一致：**UNVERIFIED**（實作時以實際輸出為準，至少確認 `result`、`is_error`、`session_id`、`total_cost_usd`、`usage` 存在）。

### 2.3 Exit code 與錯誤

- 成功 exit code 0；失敗非 0。無效旗標的錯誤寫到 stderr；**執行中的失敗（如未登入）會以 result 形式印在 stdout**，因此必須同時檢查 exit code 與 `is_error`。
- SIGTERM 結束時 exit code 143。Windows 上 `subprocess` 的 `kill()`/`terminate()` 對應 TerminateProcess，行為是否等同 SIGTERM：**UNVERIFIED**。
- stdin 管線上限 10MB。

### 2.4 Timeout

- CLI **沒有**整體 wall-clock timeout 旗標；用 `--max-turns`、`--max-budget-usd` 限制，外層用 Python `subprocess.run(..., timeout=N)` 強制中止。
- `BASH_DEFAULT_TIMEOUT_MS`：Bash tool 單一指令 timeout；背景工作等待上限 `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`（預設 10 分鐘）。本專案以 `--tools ""` 停用工具時不受影響。
- MCP 啟動等待 `MCP_TIMEOUT` 預設 30 秒。

### 2.5 Windows 支援

來源：<https://code.claude.com/docs/en/setup>

- 支援 Windows 10 1809+；安裝：`irm https://claude.ai/install.ps1 | iex` 或 `winget install Anthropic.ClaudeCode`。
- 原生 Windows 不需 WSL；Git for Windows 為選用（提供 Bash tool），沒有時使用 PowerShell tool。原生 Windows **不支援 sandboxing**（WSL 2 才支援）。
- 憑證存於 `%USERPROFILE%\.claude\.credentials.json`。

## 3. Claude Agent SDK（Python）替代方案

來源：<https://code.claude.com/docs/en/agent-sdk/overview>、<https://code.claude.com/docs/en/agent-sdk/python>

- 安裝：`pip install claude-agent-sdk`；`query(prompt, options=ClaudeAgentOptions(...))` 非同步迭代訊息，最後一則為 `ResultMessage`。
- `ClaudeAgentOptions`：`tools`、`allowed_tools`、`disallowed_tools`、`system_prompt`、`permission_mode`、`max_turns`、`model` 等，與 CLI 旗標對應。
- SDK 內部會執行 Claude Code binary（"A library that runs the Claude Code binary"）。
- 授權條款：Agent SDK 受 Commercial Terms 規範。官方明文：

> "Unless previously approved, Anthropic does not allow third party developers to offer claude.ai login or rate limits for their products, including agents built on the Claude Agent SDK. Use the API key authentication methods described in the Quickstart instead."

**對本專案的評估**：只需要「單輪文字生成」，Agent SDK 的 agent loop/tools 是多餘的。若要程式化呼叫 Claude，**直接用 Anthropic Python SDK（`anthropic`）+ API key 更簡單**；Agent SDK 僅在需要 Claude Code 內建工具時才值得引入。

## 4. 條款 / 使用政策：訂閱登入 vs API key

### 4.1 官方原文

Claude Code Legal and compliance（<https://code.claude.com/docs/en/legal-and-compliance>）：

> "Advertised usage limits for Pro, Max, and Ultra plans assume ordinary, individual usage of Claude Code and the Agent SDK."

> "**OAuth authentication** is intended exclusively for purchasers of Claude Free, Pro, Max, Ultra, Team, and Enterprise subscription plans and is designed to support ordinary use of Claude Code and other native Anthropic applications."

> "**Developers** building products or services that interact with Claude's capabilities, including those using the Agent SDK, should use API key authentication through Claude Console or a supported cloud provider. Anthropic does not permit third-party developers to offer Claude.ai login into their own applications, or to route requests through Free, Pro, Max, or Ultra plan credentials on behalf of their users."

> "Nor does it prevent an end user from signing in to the unmodified Claude Code binary with their own Claude subscription..."

> "Anthropic reserves the right to take measures to enforce these restrictions and may do so without prior notice."

Consumer Terms（<https://www.anthropic.com/legal/consumer-terms>，effective Oct 8, 2025）§3 第 7 項禁止以 "automated or non-human means, whether through a bot, script, or otherwise" 存取服務，但開頭例外為：

> "Except when you are accessing our Services via an Anthropic API Key or where we otherwise explicitly permit it"

Authentication 文件（<https://code.claude.com/docs/en/authentication>）明文提供 `claude setup-token`：

> "For CI pipelines, scripts, or other environments where interactive browser login isn't available, generate a one-year OAuth token with `claude setup-token`" … "This token authenticates with your Claude subscription and requires a Pro, Max, Ultra, Team, or Enterprise plan."

### 4.2 解讀

1. **個人 script 呼叫未修改的 `claude -p`、用自己的訂閱、只給自己用** → 官方文件明確為 scripts 提供 `setup-token`，屬 "where we otherwise explicitly permit it"，**解讀為允許**，但需維持 "ordinary, individual usage" 的量級（不要高頻批次、不要長時間無人值守大量呼叫）。
2. **把自己的訂閱憑證嵌入「產品」給其他人用、或擷取/儲存 claude.ai session token** → 明確禁止。本專案不得讀取或複製 `.credentials.json`。
3. **Agent SDK + 訂閱** → 官方文字指向 API key；為避免爭議，**Agent SDK 一律用 API key**。
4. 若要絕對無灰色地帶 → 使用 **Anthropic API key（Console）**，條款完全清楚。

### 4.3 計費與額度

- 訂閱：Claude 與 Claude Code **共用額度**；Pro/Max 有 5 小時 session limit 與 weekly limit（<https://support.claude.com/en/articles/11145838-using-claude-code-with-your-pro-or-max-plan>）。超額可開 usage credits 或改用 API credits。
- **陷阱**：若環境變數有 `ANTHROPIC_API_KEY`，`-p` 模式「the key is always used when present」→ 改走 API 計費。認證優先序：cloud provider → `ANTHROPIC_AUTH_TOKEN` → `ANTHROPIC_API_KEY` → `apiKeyHelper` → `CLAUDE_CODE_OAUTH_TOKEN` → profile → `/login` 訂閱。
- API：按 token 計費、有 rate-limit tier；無免費額度，最低儲值 $5（<https://platform.claude.com/docs/en/about-claude/pricing>）。
- 資料使用：Consumer 方案 Materials 可能被用於訓練 "unless you opt out"（Consumer Terms §4）；Commercial（API/Team/Enterprise）適用 Commercial Terms（預設不訓練之細節：**UNVERIFIED**，未逐字查證）。

## 5. 供應商比較

### 5.1 Anthropic API 定價（per MTok, USD）

來源：<https://platform.claude.com/docs/en/about-claude/pricing>（2026-12-07）

| Model | Input | 5m cache write | Cache hit | Output | Batch (in/out) |
|---|---|---|---|---|---|
| `claude-opus-5-5` | $4 | $5 | $0.20 | $20 | $2 / $10 |
| `claude-sonnet-5-5` | $2 | $2.50 | $0.10 | $10 | $1 / $5 |
| `claude-haiku-5-5`（prompt ≤100K tokens） | $0.10 | $0.125 | $0.01 | $0.50 | $0.05 / $0.25 |
| `claude-haiku-5-5`（prompt >100K tokens） | $0.50 | $0.625 | $0.05 | $2.50 | $0.25 / $1.25 |

- 粗估：一份 cover letter（約 3K input + 1K output）在 Sonnet 5.5 ≈ $0.016；Opus 5.5 ≈ $0.032。
- `inference_geo: "us"` 會乘 1.1x。

### 5.2 Ollama（本機）

來源：<https://docs.ollama.com/windows>、<https://docs.ollama.com/api/openai-compatibility>、<https://ollama.com/library>

- 成本：API 呼叫 $0（僅本機電力/硬體）。
- Windows：Windows 10 22H2+；`OllamaSetup.exe` 免系統管理員；NVIDIA driver 551.61+、AMD（ROCm/Vulkan）。API 在 `http://localhost:11434`；模型存於 `%HOMEPATH%\.ollama`（可用 `OLLAMA_MODELS` 改）。
- OpenAI 相容端點：`http://localhost:11434/v1/`（`/v1/chat/completions` 等），API key 欄位 "required but ignored"。
- 建議小模型（中文/多語）：`qwen3`（4b/8b/14b）、`qwen3.5`（4b/9b）、`gemma3`（4b/12b）、`gemma4`（e4b/12b）。實際中文寫作品質與所需 VRAM：**UNVERIFIED**，需本機實測（8GB VRAM 建議先試 4b–8b 量化版）。

### 5.3 OpenAI-compatible 選項（簡述）

Ollama 本身提供 OpenAI 相容 API，因此本專案可用單一 `httpx` client 介接 Ollama；其他 OpenAI-compatible 雲端服務（OpenAI、Azure 等）同樣屬「外部 LLM」，受相同隱私限制，不在本研究範圍。

### 5.4 比較表

| 面向 | Claude Code headless（訂閱） | Anthropic API | Ollama 本機 |
|---|---|---|---|
| 邊際成本 | 計入訂閱額度 | 按 token | $0 |
| 條款明確度 | 個人用途解讀為允許；有「ordinary usage」限制 | 最清楚 | 無（看模型授權） |
| 品質 | 高 | 高 | 中（依模型） |
| 資料離開本機 | 是 | 是 | **否** |
| 延遲/穩定 | 啟動 binary 有額外開銷；受 5h/weekly limit | 穩定 | 依硬體 |
| 實作 | `subprocess` + JSON 解析 | `anthropic` SDK | `httpx` 呼叫 localhost |

## 6. 建議（依隱私規則：不得把 Taiwan PDPA 個資、公司機密送往外部 LLM）

| 任務 | 輸入內容 | 建議供應商 | 理由 |
|---|---|---|---|
| (a) Research brief（公司/職缺研究） | 公開的公司資訊、JD | **Claude**（headless 訂閱或 API，Sonnet 5.5） | 無個資；需要較好的綜整能力。送出前確認 prompt 不含自己姓名/聯絡方式。 |
| (b) Post draft（LinkedIn 貼文草稿） | 主題、公開技術內容 | **Claude**（去識別化後） | 不放姓名、現任/前任公司內部資訊、同事名字；含公司內部專案細節時改用 Ollama。 |
| (c) Cover letter | 履歷、經歷、個人資料 | **Ollama 本機** | 履歷屬本人個資（PDPA 範圍），規則禁止送外部 LLM。替代做法：用 Claude 產生「含 placeholder 的通用範本」（如 `{{NAME}}`、`{{PAST_ROLE}}`），再於本機以程式填入。 |

額外規則：

1. **不要用公司 Team/Enterprise 帳號**跑個人求職工具：組織政策載明對話屬公司資產，個人求職內容不應進入公司帳號。若用 Claude，使用個人 Pro/Max 或個人 API key。
2. 在送往外部 LLM 前加一層本機 **redaction 檢查**（email、電話、身分證字號、姓名清單 regex），命中即阻擋並改走 Ollama。
3. 所有 LLM 輸出僅為草稿，須人工審閱後才可使用。
4. Provider 抽象建議：`LLMProvider` 介面只需 `generate(prompt, system) -> text`，實作 `OllamaProvider`、`ClaudeCliProvider`（或 `AnthropicApiProvider`）兩種即可，避免過度抽象。

## 7. 參考來源（存取日期 2026-12-07）

- Run Claude Code programmatically：<https://code.claude.com/docs/en/headless>
- CLI reference：<https://code.claude.com/docs/en/cli-reference>
- Authentication：<https://code.claude.com/docs/en/authentication>
- Legal and compliance：<https://code.claude.com/docs/en/legal-and-compliance>
- Advanced setup（Windows）：<https://code.claude.com/docs/en/setup>
- Agent SDK overview：<https://code.claude.com/docs/en/agent-sdk/overview>
- Agent SDK Python reference：<https://code.claude.com/docs/en/agent-sdk/python>
- Consumer Terms of Service：<https://www.anthropic.com/legal/consumer-terms>
- Using Claude Code with Pro/Max：<https://support.claude.com/en/articles/11145838-using-claude-code-with-your-pro-or-max-plan>
- Claude API pricing：<https://platform.claude.com/docs/en/about-claude/pricing>
- Ollama Windows：<https://docs.ollama.com/windows>
- Ollama OpenAI compatibility：<https://docs.ollama.com/api/openai-compatibility>
- Ollama library：<https://ollama.com/library>
