# Data Model

> 唯一真實來源：[`copilot/migrations/`](../../copilot/migrations/)（`001_base.sql` 基礎、`002_phase1.sql` Phase 1–5、`003_phase6.sql`、`004_job_indexes.sql`）。新增變更請加新的 `NNN_*.sql`，不要改已套用的檔案；同時更新本文件（D-022）。

## 1. 原則

- **原始紀錄 + SQL View**：統計（技能需求、技能缺口、求職漏斗）用 view 即時計算，不維護彙總表（`v_skill_demand`, `v_skill_gap`, `v_application_funnel`）。
- **證據隨資料走**：KB 條目有 `evidence_source` + `verification`；JD 事實有 `evidence`（JD 原句）+ `extractor`；匹配報告保存每個維度的證據 JSON。
- **可見度旗標在資料層強制**：`kb_item` 有 CHECK 約束：`confidential`/`secret` 的資料不可能被標成 `allowed_for_resume/public/llm`（已有測試）。
- **外部輸入標記不可信**：`job.description`、`source.text` 只當資料使用，永不拼接進 system prompt。
- **對外動作只有一張表**：`outbox`（冪等鍵 UNIQUE）。

## 2. ER 概覽

```mermaid
erDiagram
  kb_item ||--o{ kb_item : parent
  kb_item ||--o{ user_skill : evidence
  company ||--o{ job : "name (soft)"
  job ||--o{ job_fact : has
  job ||--|| job_match : scored
  job ||--o{ application : "applied to"
  application ||--o{ application_event : history
  post ||--o{ post_source : cites
  source ||--o{ post_source : cited_by
  post ||--o{ post_metric : measured
  post ||--o{ outbox : "published via"
```

## 3. 資料表說明

| 表 | 用途 | 關鍵欄位 / 約束 |
|---|---|---|
| `kb_item` | 個人職涯知識庫（經歷、專案、成就、故事、證照、寫作樣本、學習紀錄…） | `kind`、`body`(JSON)、`verification`、`confidentiality`、`allowed_for_*`、`retention`；CHECK 防止機密被標為可分享 |
| `user_skill` | 使用者技能（canonical 名稱、程度、證據） | `level ∈ expert/proficient/working/learning`；與 JD 用同一份技能詞彙（`copilot/jobs/parse.py: SKILLS`） |
| `company` | 目標/封鎖公司、ATS 與 board token | `status ∈ target/neutral/blocked` |
| `job` | 標準化職缺 | `UNIQUE(source, source_job_id)` 使重抓冪等；`fingerprint` 跨來源去重；`raw` 保留原始 JSON 以便重新解析 |
| `job_fact` | JD 結構化事實 | `fact_type`、`value`、`evidence`（逐字 JD 片段）、`extractor`（`rules:v1` / `llm:<model>`） |
| `job_match` | 匹配結果 | `rubric_version`、`score`（程式計算）、`hard_fail`、`report`(JSON) |
| `application` / `application_event` | 求職追蹤 | 13 種狀態；`application_event.dedup_key UNIQUE`（同一封 Email 處理兩次不重複） |
| `source` | 內容研究來源 | `url` 正規化 UNIQUE、`source_class`、`reliability 1–5`、`published_at`、`content_hash` |
| `post` / `post_source` | 文章與其引用來源 | `state`（12 態）、`brief`(JSON)、`review`(JSON)、`approved_at` + `approved_hash` |
| `workflow_event` | 所有狀態轉換的稽核軌跡 | `actor ∈ human/system/llm:<model>` |
| `post_metric` | 文章成效（手動或 CSV） | `source ∈ manual/csv/api`；LinkedIn 個人帳號無 analytics API |
| `outbox` | 對外動作 | `idempotency_key UNIQUE`、6 種狀態（含 `needs_reconcile`）、`attempts`、`next_attempt_at` |
| `llm_audit` | 每次外部 LLM 呼叫 | 只存 payload 的 sha256，不存內容；`redactions`、`blocked` |

## 4. 資料分級（Confidentiality）

| 等級 | 例子 | 可進 git？ | 可送外部 LLM？ | 可上履歷/公開文章？ |
|---|---|---|---|---|
| `public` | 已發表文章、公開 JD、公開官方文件 | ✅ | ✅（含免費層） | ✅ |
| `personal` | 技能清單、職涯目標、去識別化經歷 | ❌（只在 private/ 或 DB） | ✅（付費/不訓練的 API） | 依旗標 |
| `private` | 完整履歷、薪資期望、聯絡人資料 | ❌ | 僅限明確允許的用途 | 依旗標 |
| `confidential` | 客戶名稱、內部架構、主機名、Log | ❌ | ❌（EgressGate 阻擋） | ❌（DB CHECK 阻擋） |
| `secret` | 密碼、API key、OAuth token | ❌ | ❌ | ❌；token 以 Fernet 加密，金鑰在 Windows Credential Manager |

## 5. 保存期限

- 第三方聯絡人（Recruiter / Hiring Manager）：最後互動後 12 個月刪除或匿名化（見 SECURITY_COMPLIANCE_RESEARCH §2）。
- 職缺：`closed_at` 後 180 天只保留 `job_fact` 統計所需欄位（description 清空）。
- `llm_audit`：保留 1 年。
- 備份：每日 30 份滾動。

## 6. 002_phase1 新增（2026-12-07）

| 物件 | 用途 |
|---|---|
| `setting(key, value JSON)` | 非秘密設定：preferences、profile、providers、linkedin、budget、resume_header（預設值在 `copilot/settings.py`） |
| `oauth_token(provider, ciphertext, scope, subject, expires_at)` | Fernet 加密的 OAuth token；金鑰在 Windows Credential Manager |
| `kb_item.external_key` + 部分唯一索引 | 匯入冪等：同一列 LinkedIn 匯出不會產生兩筆 KB |
| `import_run(kind, file_name, file_sha256, report)` | 匯入紀錄與欄位檢查報告（只含欄位名與筆數，不含連絡人內容） |
| `job.triage` | new / shortlisted / applying / ignored（與 application 分開） |
| `post.visual_spec`, `post.extras` | 技術圖 DSL 原文；hashtags/建議時間等（預留） |
| `application.url`, `application.notes` | 追蹤器欄位 |
| `resume_version` | 每次生成的履歷（Markdown、sha256、檔案路徑、真實性報告） |
| `v_job_list` | 未關閉職缺 + 分數 + hard_fail + 簽證事實，供列表頁 |

LinkedIn 匯出 schema：真實匯出檔到手後在此記錄實際 CSV 檔名與欄位（O-01）。

## 7. 003_phase6 / 004 新增（2026-12-07）

| 表 / 欄位 | 用途 |
|---|---|
| `inmail_ledger` | 手動 InMail 帳本（餘額 = SUM(delta)）；Premium 無 API |
| `premium_insight` | 使用者手動抄錄的 Premium 洞察 |
| `job_label` | 人工「適合/也許/不適合」標註，供 rubric 校準（T-05），不自動回饋 |
| `cover_letter` | 求職信版本 + 真實性報告（引用的 KB id、缺口、無依據數字/技能） |
| `interview_answer` | 英語面試練習答案 + 規則式回饋 |
| `topic_idea` | 自動選題（職缺需求 / RSS）；只存標題/連結/日期 |
| `calendar_entry` | 面試行程（匯出 .ics） |
| `llm_audit.cost_usd`, `llm_audit.ok` | 每次 LLM 呼叫的回報費用與成功與否 → 每月上限 |
| 004 索引 | `job(company, closed_at)`、`job` 覆蓋索引、`job_fact(job_id, fact_type, value)`、`job_match(hard_fail, score)`：9k 筆時公司清單 22 s → 0 s、職缺清單 2.5 s → 0.4 s |

`post.extras`（JSON）現在包含：`hashtags`、`suggested_time`、`zh`（中文對照，標示 provider/mock）、`image`（path/sha256/bytes/alt）、`image_approved_sha`。
本機檔案：`private/resumes/`（履歷副本）、`private/denylist_candidates.json`、`data/images/`、`output/applications/`——皆 git-ignored。

## 8. 待補

- `contact` / `interaction`（Networking CRM，欄位見 NETWORKING_RESEARCH）
- `learning_item`、`interview_story`（可先用 `kb_item.kind` 承載）
- FTS5 虛擬表：`kb_fts`、`source_fts`、`job_fts`

## 9. Migration 005 — 可復原的知識庫去重（第四輪）

| 物件 | 用途 |
|---|---|
| `kb_item.merged_into` | NULL = 有效紀錄；非 NULL = 此紀錄是重複，指向保留的紀錄。清單、Master Resume、技能佐證預設排除被合併者；資料本身完整保留 |
| `kb_merge` | 去重稽核與審核佇列：`kept_id`、`merged_id`、`kind`、`score`、`confidence`(high/low)、`method`（如 `rules+embedding:paraphrase-multilingual-MiniLM-L12-v2`）、`reasons`(JSON)、`status`(suggested/applied/undone/rejected)、`decided_by`(system/human)、時間戳；`UNIQUE(kept_id, merged_id)` |

規則：合併不刪除任何列、不改 `verification`；復原只清除指標；被拒絕/復原的組合不會再被建議。被合併經歷底下的成就在 Master Resume 中歸到保留的經歷。

其他第四輪狀態（不在 DB schema 中）：`post.extras` 新增 `discovery`、`cross_check`、`quality`、`runs`（每步耗時/成本/修訂要求）、`versions`（最近 20 版草稿）；每日流程狀態在 `data/ops/state-*.json`。
