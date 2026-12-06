# Vector Search 與套件 Metadata Probe（2026-12-06）

這些是本機的真實執行結果，不是 mock。資料全部是合成的（隨機向量），沒有使用任何真實履歷或 JD。

環境：Windows 11 Pro 10.0.26300、Python 3.13（python.org build；stdlib `sqlite3` 版本是 SQLite 3.50.4），臨時 venv 放在 scratchpad（沒有安裝到專案）。

## 1. sqlite-vec

- `pip install sqlite-vec` 安裝成功，抓到的是 Windows wheel，版本 `vec_version()` = v0.1.9
- stdlib `sqlite3` 用 `db.enable_load_extension(True); sqlite_vec.load(db)` 載入成功
- `sqlite_compileoption_used('ENABLE_FTS5')` = 1，**FTS5 可以用**

| 測試 | 結果 |
|---|---|
| `vec0` 虛擬表，float[384]，插入 5,000 筆（`executemany`，記憶體 DB） | 0.03 s |
| `WHERE embedding MATCH ? AND k = 5`，跑 20 次取平均（暴力 KNN） | **1.4 ms / 次** |
| 正確性：用第 42 筆當查詢向量 | top-1 = (42, 0.0) ✅ |

每種設定只跑一次，所以只能當量級參考。真實文字 embedding 的分佈和隨機向量不同，但暴力 KNN 的成本主要由 N×D 決定，影響不大。

核心邏輯（重現用）：

```python
db = sqlite3.connect(":memory:"); db.enable_load_extension(True); sqlite_vec.load(db)
db.execute("create virtual table v using vec0(embedding float[384])")
db.executemany("insert into v(rowid, embedding) values (?,?)", rows)   # rows: (id, struct.pack('384f', ...))
db.execute("select rowid, distance from v where embedding match ? and k = 5", (q,)).fetchall()
```

## 2. 依賴數（`pip install --dry-run --ignore-installed --report`，數字包含套件本身）

| 套件 | 套件總數 |
|---|---|
| temporalio（只有 client） | 5 |
| openai | 14 |
| ag2 | 14 |
| anthropic | 16 |
| pydantic-ai-slim | 17 |
| google-genai | 26 |
| dspy | 27 |
| langgraph | 38 |
| langgraph-checkpoint-sqlite | 38 |
| openai-agents | 39 |
| instructor | 44 |
| litellm | 61 |
| prefect | 106 |
| crewai | 121 |
| agent-framework | 207 |

## 3. PyPI 最新版本與日期（PyPI JSON API）

| 套件 | 版本 | 上傳日 | 2025-12-06 之後的 release 數 |
|---|---|---|---|
| langgraph | 1.2.25 | 2026-12-01 | 53 |
| langgraph-checkpoint-sqlite | 3.1.3 | 2026-10-30 | 8 |
| crewai | 1.15.50 | 2026-12-04 | 353 |
| autogen-agentchat | 0.7.5 | 2025-09-30 | 0 |
| ag2 | 1.4.0 | 2026-11-29 | 39 |
| agent-framework | 1.26.0 | 2026-11-12 | 54 |
| pydantic-ai / pydantic-graph | 2.79.0 | 2026-12-04 | 192 |
| openai-agents | 0.26.2 | 2026-12-01 | 84 |
| claude-agent-sdk | 0.2.190 | 2026-12-04 | 152 |
| instructor | 1.18.0 | 2026-11-26 | 12 |
| dspy | 3.5.0 | 2026-11-10 | 12 |
| temporalio | 1.37.0 | 2026-11-24 | 25 |
| prefect | 3.9.6 | 2026-11-30 | 269 |
| dagster | 1.13.32 | 2026-12-04 | 63 |
| litellm | 1.112.2 | 2026-12-04 | 270 |
| anthropic | 2.17.0 | 2026-12-03 | 100 |
| openai | 3.65.0 | 2026-12-05 | 125 |
| google-genai | 3.7.0 | 2026-12-02 | 72 |
| ollama | 0.6.5 | 2026-12-03 | 4 |
| sentence-transformers | 6.3.0 | 2026-11-11 | 17 |
| sqlite-vec | 0.1.9 | 2026-03-31 | 12 |
| chromadb | 1.5.9 | 2026-05-05 | 14 |
| lancedb | 0.42.1 | 2026-11-30 | 21 |
| pymongo | 4.20.2 | 2026-11-25 | 11 |

GitHub API（2026-12-06）：`microsoft/autogen` 回傳 `archived=true`；`asg017/sqlite-vec` 最後 push 是 2026-05-18；`BerriAI/litellm` 的 license SPDX 是 `NOASSERTION`。
