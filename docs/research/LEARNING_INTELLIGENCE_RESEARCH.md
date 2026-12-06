# 學習情報研究（Learning Intelligence Research）

- 研究日期：2026-12-06（所有價格皆以此日為檢查日）
- 狀態標記：VERIFIED、PARTIALLY VERIFIED、UNVERIFIED、UNKNOWN
- 相關：使用者另有一個個人專案 **mongodb-dba-trainer**（MongoDB Associate DBA 備考工具，FastAPI + SQLite）

## TL;DR

1. **LinkedIn Learning API 只開放給企業與 LMS 整合**（Reporting API 以 Enterprise Account 為單位，需管理員產生 API key）。個人訂閱者 **沒有** 可用的 API → 改為手動記錄，或匯入 LinkedIn 官方 data export。
2. **MongoDB 認證目前有 4 張**：Associate Developer、Associate Database Administrator、Associate Data Modeler、Associate Atlas Administrator。官方 blog（2026-08-18）把 Data Modeler、DBA、Atlas Administrator 三條路線與 Skill Badges 綁在一起，**完成整條 learning path 可享考試 5 折**（VERIFIED）。考試費用 $150 USD 為 PARTIALLY VERIFIED（官方頁面由 JS 渲染，無法讀取）。
3. 與資料工程相關的其他認證：Confluent CCDAK/CCAAK、Databricks DE Associate/Professional、AWS Data Engineer Associate、Google Professional Data Engineer。價格多數只能做到 PARTIALLY VERIFIED（見 §3）。
4. **不要在 copilot 裡重做 MongoDB 備考**。在 mongodb-dba-trainer 加一個簡單的 `export-progress` JSON 匯出（目前不存在，已確認），copilot 只匯入「各 topic 的正確率、最後練習時間、是否通過模擬考」。
5. 學習閉環：JD skill gap → 學習計畫 → 完成紀錄（附 evidence）→ 升級為 `verified` skill 或 achievement → 成為 LinkedIn 貼文題材與 resume 素材。

---

## 1. 學習平台 API 現況

| 平台 | API | 個人可用？ | 證據 | 狀態 |
|---|---|---|---|---|
| **LinkedIn Learning** | learningAssets（catalog）、learningClassifications、learningActivityReports（Reporting）、xAPI webhooks、SSO、SCIM、LMS 整合 | **否**。文件對象是「developers building integrations with LinkedIn Learning and technical administrators configuring LinkedIn Learning instances」；Reporting API 以 `urn:li:enterpriseAccount` 為單位彙總，「Integrate LinkedIn Learning enterprise reporting data」，API key 由企業管理員提供 | learn.microsoft.com/en-us/linkedin/learning/ 與 learning-activity-reports 頁面 | VERIFIED（企業導向）；「個人完全無法申請」是根據文件結構推論，屬 PARTIALLY VERIFIED |
| **Coursera** | `https://api.coursera.org/api/courses.v1`（catalog） | 只有 catalog。2026-12-06 未帶憑證 curl 回傳 HTTP 200，`total: 26460`，但找不到官方的現行文件與 ToS。個人學習進度沒有公開 API | 本機 curl（VERIFIED 可回應）；第三方目錄 apis.io | catalog 可用：VERIFIED；官方支援與條款：UNKNOWN |
| **edX** | Course Catalog API（**beta**），需要申請 REST 憑證；文件註明「purely informational… should not be utilized for affiliate marketing」；Enterprise API 給機構使用 | 需要申請，個人進度無 API | course-catalog-api-guide.readthedocs.io | PARTIALLY VERIFIED |
| **MongoDB University**（learn.mongodb.com） | 沒有找到公開 API | 否 | 搜尋無結果 | UNKNOWN（推定沒有） |
| **Anthropic Academy**（anthropic.skilljar.com） | Skilljar 平台；沒有找到給學員的 API | 否 | 第三方報導（免費、有完課證書，課程數 13 到 21 門，說法不一） | PARTIALLY VERIFIED |
| **OpenAI Academy / Certifications** | Academy 課程透過 Gradual 平台，完成可得 badge（評量 ≥80%）；help center 寫明「badges and pathway certificates of completion are not certifications」；OpenAI Certifications 在 2025-12-09 宣布，2026 年逐步開放 | 否 | help.openai.com（搜尋摘要）、openai.com/index/openai-certificate-courses | PARTIALLY VERIFIED |
| **Credly**（MongoDB、Anthropic 等的 badge 發放平台） | 個人 badge 有公開頁面，可手動貼 URL 作為 evidence | 手動 | MongoDB blog 提到 Skill Badges 與 certification 皆可透過 Credly 分享（VERIFIED） | — |

**結論**：所有學習平台都採用 **手動加 evidence URL** 的方式（例如 Credly badge 連結、完課證書 PDF 存在 `private/`）。Coursera catalog 只用來在學習計畫中「推薦課程」（可選 provider，有 mock 實作，每日最多呼叫一次）。**不爬** LinkedIn Learning 或任何需要登入的頁面。

---

## 2. MongoDB University 與認證

| 認證 | 證據 | 狀態 |
|---|---|---|
| MongoDB Associate Developer | learn.mongodb.com/pages/mongodb-associate-developer-exam（頁面存在，內容由 JS 渲染） | PARTIALLY VERIFIED |
| MongoDB Associate Database Administrator | learn.mongodb.com/pages/mongodb-associate-dba-exam；MongoDB blog 2026-08-18 列為三條路線之一 | VERIFIED（存在） |
| MongoDB Associate Data Modeler | blog「New Data Modeling Learning Path and Certification」（2024-03-20）；Credly badge 頁面 | VERIFIED（存在） |
| MongoDB Associate Atlas Administrator | learn.mongodb.com/pages/mongodb-atlas-administrator-exam；2026-08-18 blog | VERIFIED（存在） |

- **2026-08-18 變更**（官方 blog，VERIFIED）：Data Modeler、DBA、Atlas Administrator 的 learning path 與 Skill Badges 對齊，學習過程中就能逐步拿到 badge；「When you complete the full certification learning path, you receive 50% off your certification exam」。DBA 路線的 badge 主題：querying、indexing、monitoring、performance tuning、security、sharding。
- **考試費用**：$150 USD。來源包括搜尋摘要中的 Data Modeler 官方頁面（「75 questions, 110 minutes, $150 USD」）、DataCamp，以及 mongodb-dba-trainer 的 `docs/certification-sources.md`（該專案已標為 medium confidence）。**PARTIALLY VERIFIED**：官方 exam 頁面由 JS 渲染，WebFetch 無法讀取，需要人工在瀏覽器確認。Data Modeler 的題數與時間在不同頁面之間有矛盾（70 題或 75 題、110 分鐘或 75 分鐘），**UNVERIFIED**。
- 對使用者的實務意義：先在 MongoDB University 完成 DBA learning path，同時取得 Skill Badges（可放在 LinkedIn 與 resume 的 Certifications 下方，標註為「Skill Badge」而非「Certification」，避免誇大），再用 5 折考試。

### 與 mongodb-dba-trainer 的整合（不重複造輪子）

已確認現況：mongodb-dba-trainer 的 `database/schema.sql` 有 `topics`、`questions`、`quiz_sessions`、`quiz_session_answers`、`mistake_book`、`topic_stats`（VIEW）、`command_trainer_attempts`、`lab_progress`、`incident_attempts` 等表，**目前沒有 export 指令**（對 `*.py` grep `export` 無結果）。

建議（需在該專案另行討論範圍；依其 CLAUDE.md，V1 已完成，新功能屬 V2 規劃）：
- 在 trainer 加一個唯讀 CLI：`python -m trainer export-progress --out progress.json`，從 `topic_stats` VIEW 輸出：

```json
{
  "schema": "mongodb-dba-trainer.progress/v1",
  "exported_at": "2026-12-06T10:00:00+08:00",
  "exam_target": "MongoDB Associate DBA",
  "topics": [
    {"topic_id": "indexing", "title": "Indexes", "attempts": 120, "accuracy": 0.82, "last_practiced_at": "2026-12-01"}
  ],
  "mock_exams": [{"taken_at": "2026-11-28", "score": 0.78, "passed": false}],
  "skill_badges": [{"name": "MongoDB Indexing", "credly_url": "https://...", "earned_at": "..."}]
}
```

- copilot 端：`learning import-trainer progress.json` → 寫入 `learning_progress`（source = `mongodb-dba-trainer`）。**單向匯入，不共用資料庫檔案**，避免兩個專案的 schema 互相耦合。
- 只匯入彙總結果，不匯入題目內容；題庫屬於 trainer 專案。

---

## 3. 其他相關認證（資料工程與 AI）

| 認證 | 價格（2026-12-06 檢查） | 證據強度 | 對 Senior DE / MongoDB DBA 的相關性 |
|---|---|---|---|
| Confluent Certified Developer for Apache Kafka（CCDAK） | $150，90 分鐘，效期 2 年 | 第三方（MentorCruise、NicheeLab），**PARTIALLY VERIFIED**；官方頁 confluent.io/certification 未讀到價格 | 高（CDC、串流） |
| Confluent Certified Administrator for Apache Kafka（CCAAK） | $150（同上） | PARTIALLY VERIFIED | 中高（偏維運） |
| Databricks Certified Data Engineer Associate | $200（未稅）；新版考試 2026-05-04 上線（官方 exam guide PDF 檔名） | 價格來自第三方（Flexera、NicheeLab），**PARTIALLY VERIFIED**；改版日期 VERIFIED（官方 PDF 標題） | 高（海外 DE 職缺常見） |
| Databricks Certified Data Engineer Professional | $200（未稅）；exam guide 日期 2026-07-03 | PARTIALLY VERIFIED | 高 |
| AWS Certified Data Engineer – Associate | $150 USD | AWS 日文官方頁加第三方，**VERIFIED**（官方頁搜尋摘要） | 高 |
| Google Cloud Professional Data Engineer | $200（舊資料，CIO）或 $450 voucher（經銷商 Global Knowledge）→ **衝突** | **UNVERIFIED** | 中高 |
| Anthropic Academy（Claude 課程） | 免費，有完課證書（非正式認證） | 第三方，PARTIALLY VERIFIED | 中（AI 工程內容，可轉成貼文題材） |
| OpenAI Academy / OpenAI Certifications | Academy 免費；Certifications 2026 年逐步開放 | PARTIALLY VERIFIED | 低到中 |

**呈現規則**：resume 上只列「已取得、附 credential URL」的認證；「準備中」只能出現在 LinkedIn 貼文或面試對話中，並以 `in_progress` 狀態誠實描述。

---

## 4. Skill gap → 學習計畫設計

```sql
CREATE TABLE skill_gaps (
  id INTEGER PRIMARY KEY, skill TEXT, source_kind TEXT,  -- 'jd' | 'interview_feedback' | 'manual'
  source_id INTEGER, demand_count INTEGER,               -- 出現在幾個目標 JD 中
  current_level TEXT, target_level TEXT, priority REAL, created_at TEXT
);
CREATE TABLE learning_items (
  id INTEGER PRIMARY KEY, gap_id INTEGER REFERENCES skill_gaps(id),
  kind TEXT CHECK (kind IN ('course','cert','book','lab','project','article')),
  title TEXT, url TEXT, provider TEXT, est_hours REAL,
  status TEXT CHECK (status IN ('planned','in_progress','done','dropped')),
  started_at TEXT, completed_at TEXT, evidence_url TEXT, evidence_note TEXT
);
CREATE TABLE learning_progress (   -- 外部匯入（例如 mongodb-dba-trainer）
  source TEXT, topic TEXT, accuracy REAL, attempts INTEGER, last_practiced_at TEXT, imported_at TEXT,
  PRIMARY KEY (source, topic)
);
```

- **優先度**用一個 SQL VIEW 即時計算：`demand_count × 目標職缺權重 × (target_level − current_level) ÷ est_hours`，不另外維護彙總表。
- **計畫產生**：LLM 只負責把 gap 拆成週計畫與建議資源。資源 URL 必須來自 catalog provider、使用者自己的清單或已知官方來源，**不讓 LLM 自行生成連結**（避免幻覺 URL），每個 URL 都要做 HTTP 200 檢查。
- **驗證**：`done` 且附 `evidence_url`（證書、Credly、GitHub repo）→ 使用者確認後 → 建立 `skill_attestations` 或 `achievements(verification_status='verified')`。只上完課不等於「有實務經驗」，achievement 的 fact 必須寫明是「完成課程與 lab」。

---

## 5. 把完成的學習轉成貼文題材

| 觸發 | 題材類型 | 範例框架 |
|---|---|---|
| 完成一個 lab 或專案 | 「我學到的 3 件事」加上可重現的小範例 | 問題 → 嘗試 → 踩坑 → 結論；附上 D2 圖 |
| 取得 Skill Badge 或認證 | 備考心得（考試範圍、資源、時間分配），**不洩漏考題**（違反考試保密協議） | 「如何準備 MongoDB Associate DBA」 |
| trainer 顯示某 topic 正確率突破瓶頸 | 概念解說（例如 index 的 ESR 規則） | 錯誤直覺 → 正確模型 → 實例 |
| 面試回饋暴露的缺口補齊 | 技術比較文 | 「Kafka vs MongoDB Change Streams 做 CDC 的取捨」 |

- 只要內容觸及工作經驗，就必須通過 confidential 檢查，避免出現客戶、內部架構或 log。
- 貼文 draft 要記錄 `source_learning_item_id`，方便日後追溯。

---

## 6. 知識庫更新流程

1. `learning_items.status = done` → 產生一張「知識卡」（摘要、關鍵概念、自己的筆記，存入 FTS5 表 `kb_notes`）。
2. 使用者核可 → 依類型升級為 `skill_attestations`（新技能）或 `achievements`（有產出物的專案）。
3. 下一次 resume tailoring 或面試題庫產生時，自動納入新的 verified 素材。
4. Windows Task Scheduler 每週執行 `copilot learning weekly-review`：列出停滯超過 14 天的 in_progress 項目，以及新出現的 JD gap。

---

## 未解問題

- MongoDB 各考試的官方現價、題數與時間（官方頁面由 JS 渲染，需要人工用瀏覽器確認）。
- Coursera catalog API 的官方使用條款（端點可回應，但沒有現行文件）。
- Google Professional Data Engineer 的現價（$200 和 $450 兩種說法衝突）。
- mongodb-dba-trainer 的 export 功能需在該專案另行開 V2 議題，不在本專案內實作。
