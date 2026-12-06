# Workflow Design

> 實作：[`copilot/content/workflow.py`](../../copilot/content/workflow.py)、[`copilot/publishing/outbox.py`](../../copilot/publishing/outbox.py)、[`copilot/tracker/email_classifier.py`](../../copilot/tracker/email_classifier.py)。測試：`tests/test_content.py`、`tests/test_publishing.py`。

## 1. 為什麼是自建狀態機

流程是固定的、需要人工 gate、要能在 Windows 上由短命 CLI 推進、要 100% 可用 mock 測試。顯式轉換表 + `workflow_event` 稽核軌跡即可滿足；Agent 框架（LangGraph 等）的價值在「模型自主決定下一步」，本系統刻意不讓模型決定下一步。框架比較見 [`../research/AI_WORKFLOW_EVALUATION.md`](../research/AI_WORKFLOW_EVALUATION.md)。

## 2. Post 狀態機

```mermaid
stateDiagram-v2
  [*] --> idea
  idea --> researching
  researching --> brief_ready
  researching --> failed
  brief_ready --> drafting
  drafting --> in_review
  in_review --> approved: HUMAN ONLY
  in_review --> changes_requested
  changes_requested --> drafting
  approved --> scheduled
  approved --> publishing
  approved --> drafting: text edited
  scheduled --> publishing
  scheduled --> approved: unschedule
  publishing --> published
  publishing --> failed
  publishing --> scheduled: retryable error
  failed --> drafting
  published --> archived
```

規則（皆有測試）：
- `approved` 只能由 `actor="human"` 觸發；核准時記錄 `approved_hash = sha256(draft)`。
- 任何編輯草稿都會把 `approved/scheduled` 退回 `drafting` 並清除核准。
- `scheduled`/`publishing` 之前、以及 outbox 實際送出前，都會再次 `assert_approved`（hash 必須等於目前文字）。

## 3. 13 階段內容生成 pipeline

| # | 階段 | 執行者 | 輸出 | 驗證 |
|---|---|---|---|---|
| 1 | Topic Selection | 人 + 推薦（規則：技能缺口 × 支柱 × 未重複 × 有可信來源） | `post(idea)` | 重複主題檢查（標題/主題 embedding 或關鍵字相似度） |
| 2 | Source Discovery | 程式（RSS/API/搜尋 Provider） | 候選 URL | 白名單/黑名單 |
| 3 | Source Evaluation | 規則（primary/secondary、reliability、日期） | `source` rows | 過期來源標記 |
| 4 | Evidence Extraction | LLM（讀取者，無工具，JSON schema） | claims + quote | **quote 必須逐字存在於來源**，否則丟棄（✅） |
| 5 | Research Brief | 程式組裝 | `post.brief` | 每個 claim 有 source_id |
| 6 | Original Angle | LLM 提案 + 人選擇 | angle | 必須連到使用者 verified 經歷或明確標為「觀點」 |
| 7 | Outline | LLM | outline | — |
| 8 | English Draft | LLM（寫作風格 profile） | draft，引用 `[Cn]` | — |
| 9 | Technical Fact-check | 程式 | 未解析引用、未引用的數字/版本句（✅） | 必須全部清零 |
| 10 | Style Review | LLM + 規則（長度 ≤3000、開頭 hook 長度） | 建議 | 人工判斷 |
| 11 | Confidentiality Review | 規則 + denylist（✅）；可選 LLM 分類器 | findings | 必須清零 |
| 12 | Originality Review | n-gram 重疊 + 最長共同字串（✅） | overlap | ≤15% 且最長連續 ≤12 字（待校準） |
| 13 | Final Draft | 人工核准 | `approved` | hash 綁定 |

另有「第一人稱經歷宣稱」檢查（✅）：`I deployed / we migrated ...` 等句子必須對應到 KB 中 verified 的紀錄，否則擋下——防止把研究內容寫成使用者實際做過的事。

## 4. Outbox 與發布

```mermaid
stateDiagram-v2
  [*] --> pending: enqueue (approved only, UNIQUE key)
  pending --> in_flight: atomic claim
  in_flight --> succeeded: 201
  in_flight --> failed_retryable: 429 / 5xx (backoff + Retry-After)
  failed_retryable --> in_flight: when due
  in_flight --> failed_permanent: other 4xx / text changed / max attempts
  in_flight --> needs_reconcile: timeout (outcome unknown)
  needs_reconcile --> succeeded: human: "it is on my profile"
  needs_reconcile --> failed_retryable: human: "not posted"
```

- 冪等鍵：`linkedin-post:{post_id}:{approved_hash}` —— 同一份核准文字最多一筆。
- 「原子認領」：`UPDATE ... WHERE state IN ('pending','failed_retryable')` 的 rowcount，避免兩個排程同時送出。
- 結果不明（逾時）**絕不自動重試**：LinkedIn Posts API 無冪等鍵，自助 App 也無法列出自己的貼文。
- Backoff：equal jitter，base 60s、上限 1h，優先遵守 `Retry-After`；最多 5 次。

### 發布觸發模式（合規待決）
LinkedIn API Terms 有「Use the Content or the APIs to automate posting」禁止條款（SECURITY_COMPLIANCE_RESEARCH §1）。因此：
- **預設 `click`**：排程時間到 → Windows 通知 + Dashboard 提醒 → 使用者按「立即發布」→ outbox。
- `schedule`（自動於排定時間送出）：程式已支援，但預設關閉，需使用者閱讀風險後在 Settings 自行開啟（OPEN_ITEMS #O-04）。

## 5. Application 狀態

`discovered → interested → shortlisted → preparing → applied → recruiter_replied → screening → interviewing → technical_interview → final_interview → offer`，以及任何時候可進入 `rejected` / `withdrawn`。
- Email 分類只產生「提議」，規則：只前進不後退（遲到的「已收到申請」不會覆蓋面試狀態）、終態不再變更、同一 message-id 只處理一次（✅）。
- Phase 5 UI：自動套用高信心類別（rejection / application_confirmation），其他類別需使用者點選確認。

## 6. 排程作業（Windows Task Scheduler）

| 作業 | 指令（Phase 1 CLI） | 頻率 | 冪等性 |
|---|---|---|---|
| 職缺抓取 | `copilot jobs fetch --all` | 每日 08:00 | `UNIQUE(source, source_job_id)` upsert |
| 職缺解析/評分 | `copilot jobs score --new` | 抓取後 | `job_match` PK = job_id，可重算 |
| 主題掃描 | `copilot topics scan` | 每週一 | `source.url` UNIQUE |
| 發布提醒 / 自動發布 | `copilot publish due` | 每 15 分鐘 | outbox 原子認領 |
| 備份 | `copilot db backup` | 每日 | 檔名含日期 |
| Token 到期提醒 | `copilot auth check` | 每日 | 無副作用 |

所有作業寫入 `logs/` 並在失敗時以非零碼結束，Task Scheduler「上次執行結果」可直接看出問題。
