# 合規人脈經營助理（Networking Assistant）研究

- 研究日期：2026-12-06
- 狀態標記：`VERIFIED` / `PARTIALLY VERIFIED` / `UNVERIFIED` / `UNKNOWN`
- 來源清單：[`research/sources/linkedin.md`](../../research/sources/linkedin.md)

---

## 1. Executive Summary

1. **設計原則：drafts-only、人類送出。** 工具只做：聯絡人 CRM（使用者自己輸入或官方匯出）、訊息/邀請草稿、追蹤提醒、活動探索。所有邀請、訊息、InMail、留言、按讚都由使用者本人在 LinkedIn 手動完成。這同時滿足專案硬規則與 LinkedIn User Agreement §8.2。
2. **User Agreement §8.2 Don'ts（2025-11-03 生效版）明確禁止**：用軟體/腳本/robot/瀏覽器外掛抓取資料（item 2）、繞過存取控制或使用上限（item 3）、用 bot 或未授權自動化存取服務、加入或下載聯絡人、發送或轉發訊息、建立/留言/按讚/分享貼文（item 13）。`VERIFIED`
3. **連線邀請 note**：免費版最多 **5 則**個人化邀請、**200 字元**；Premium **無限則**、**300 字元**（官方 Help a6239760；未說明 5 則的計算週期）。`VERIFIED`
4. **每週邀請上限**：官方**未公布數字**；官方只說被限制後「一週後」可再送、無法購買解除。坊間「每週約 100 則」為 `UNVERIFIED`。工具應以「每週自我上限（預設 20）」做保守提醒，而非逼近任何推測上限。
5. **InMail**：LinkedIn 官方建議主旨短、具體、個人化；本文提及共同點；不要群發。官方數據多為多年前的舊資料（如「主旨 ≤3 字回覆率 +14%」），標 `PARTIALLY VERIFIED`。
6. **活動探索**：以官方活動頁 + 使用者手動新增為主。Meetup API 需 Meetup Pro 訂閱且需審核 → 不採用 API，改為使用者貼上活動網址、工具解析公開頁面 metadata（僅限使用者提供的單一 URL，且需尊重該站條款）或純手動輸入。

---

## 2. LinkedIn 條款中與自動化相關的禁止事項

### 2.1 User Agreement（https://www.linkedin.com/legal/user-agreement，生效日 2025-11-03）`VERIFIED`

| 條款 | 原文重點 | 對本工具的意義 |
|---|---|---|
| §8.2 Don'ts, item 2 | 「Develop, support or use software, devices, scripts, robots or any other means or processes」用於 scrape/copy profile 及其他資料，列舉明確包含「**browser plugins and add-ons**」（逐字引文僅取片段；完整句子請以官方頁為準） | 不做任何 scraping、不用瀏覽器擴充讀取 LinkedIn 頁面 |
| §8.2 item 3 | 「Override any security feature or bypass or circumvent any access controls or **use limits** of the Services」 | 不嘗試繞過邀請上限、付費牆、地區限制（例如 DMA API 的 EEA 限制） |
| §8.2 item 13 | 「Use bots or other unauthorized automated methods to access the Services, **add or download contacts, send or redirect messages, create, comment on, like, share, or re-share posts**, or otherwise drive inauthentic engagement」 | 邀請/訊息/互動全部人工；即使 API `w_member_social` 技術上可留言按讚，本工具也不實作 |
| §3.4 | LinkedIn 可限制連線數與聯絡其他會員的能力 | 邀請上限可能隨時變動，工具不應硬編碼官方數字 |

> 註：§8.2 的 item 編號依 2026-12-06 讀取的版本；LinkedIn 更新條款時編號可能變動，引用時以條文內容為準。

### 2.2 Professional Community Policies（https://www.linkedin.com/legal/professional-community-policies）`VERIFIED`（頁面未標示生效日）

| 段落 | 原文重點 |
|---|---|
| Be professional | 「Do not spam members or the platform.」；「Do not use our invitation feature to send promotional messages to people you don't know or to otherwise spam people.」 |
| Be professional | 「Don't do things to artificially increase engagement with your content」；不要事先約好互相按讚/分享（engagement pod） |
| Be safe | 禁止「sale of scraped data」 |
| Be trustworthy | 「Do not share content that is false, misleading, or intended to deceive.」；合成/竄改媒體須清楚揭露 |

設計含意：
- 不提供「互讚群組」或「自動互動」功能。
- 邀請草稿必須是**針對個人、有明確理由**的內容，不得為推銷模板。
- 貼文與訊息不得含不實經歷（與專案 Truthfulness 規則一致）。

### 2.3 API Terms
官方 API 也不提供連線、訊息、邀請相關的 open permission（Getting Access 頁），因此**沒有任何合規的自動化邀請/訊息路徑**。`VERIFIED`

---

## 3. 邀請與 InMail 的限制數據

| 項目 | 數值 | 狀態 | 來源 |
|---|---|---|---|
| 免費版個人化邀請 note | 最多 5 則，200 字元；週期未說明 | VERIFIED | Help a6239760 |
| Premium 個人化邀請 note | 無限則，300 字元 | VERIFIED | Help a6239760 |
| 每週邀請上限 | 官方未公布 | UNKNOWN（官方）；第三方「約 100/週」= UNVERIFIED | Help a550555；第三方 Pulse 文章 |
| 被限制後 | 一週後恢復，無法縮短、無法購買、撤回邀請也無效 | VERIFIED | Help a550555 |
| 活動邀請（Page admin） | 每位 admin 每週 1,000 則，跨活動共用 | VERIFIED | Help a550496 |
| InMail 主旨/本文字數上限 | 官方 Help 未寫 | UNKNOWN | Help a6239760 |
| InMail credit 退回 | 90 天內被接受/拒絕/回覆即退回 | VERIFIED | Help a543695 |
| 免費版接收 InMail | 可接收（無限） | VERIFIED | Help a545596 |

**工具設計：**
- 草稿產生器輸出兩個長度版本：≤200 字元（免費版）與 ≤300 字元（Premium），以 Python `len()` 計算並在 UI 顯示剩餘字元（LinkedIn 對中文/emoji 的計數方式 `UNKNOWN`，保守留 10% 緩衝）。
- 「本週已送邀請」由使用者手動點選累計；超過使用者自訂上限（預設 20/週）時顯示提醒。不顯示「LinkedIn 上限還剩多少」這種推測數字。
- 建議優先「不附 note 的邀請 + 事後在接受後發訊息」作為免費版節省 note 額度的策略——這是建議，不是自動化。

---

## 4. InMail / 訊息撰寫準則（取自 LinkedIn 官方指引）

| 準則 | 官方說法 | 狀態 | 來源 |
|---|---|---|---|
| 主旨短 | 「keeping a subject line to three words or less increases your chances of getting a response by 14%」（Sales Solutions）；另一官方頁建議 4–5 字 | PARTIALLY VERIFIED（官方，但資料年代久遠、彼此不一致） | business.linkedin.com/sales-solutions/resources/improve-inmail-response-rates/grab-them-with-a-subject-line；business.linkedin.com/talent-solutions/.../4-quick-ways... |
| 主旨個人化 | 自然地加入對方姓名或可識別元素（城市、產業、興趣） | PARTIALLY VERIFIED | linkedin.com/business/sales/blog/inmail/inmail-subject-line-tips-for-a-higher-response-rate |
| 主旨直接、資訊明確 | 「A direct, informative subject line helps capture the attention of the recipient」 | VERIFIED（Recruiter Help） | linkedin.com/help/recruiter/answer/a414149 |
| 個人化勝過群發 | 個人化訊息比 bulk 訊息回覆率高約 15% | PARTIALLY VERIFIED（舊資料） | linkedin.com/business/talent/blog/product-tips/get-more-inmail-responses |
| 提及共同點 | 提及共同興趣/背景展示你做過功課 | PARTIALLY VERIFIED | 同上系列官方部落格 |

**草稿模板結構（工具內建）：**
1. 主旨：≤6 個英文字，包含具體連結點（例：「MongoDB.local talk on sharding」）。
2. 第一句：為什麼是「你」——引用對方公開的演講/文章/職缺（使用者提供的連結）。
3. 第二句：我是誰——一句話、只引用 `verified` 經歷。
4. 請求：小而明確（15 分鐘、單一問題、是否方便推薦合適聯絡人），不要求內推作為第一步。
5. 結尾：給對方容易拒絕的出口。
6. 長度：InMail 本文建議 ≤ 120 英文字（工具的預設值，非官方規定 → 標示為本專案慣例）。

LLM 產生草稿時：對方資訊只來自使用者貼上的公開內容；**不得**送 confidential 資料到外部 LLM；草稿永遠需要 `approved_at` 後才顯示「複製」按鈕的「已核准」狀態。

---

## 5. 聯絡人 CRM 設計

### 5.1 資料來源（全部合規）
| 來源 | 分類 | 說明 |
|---|---|---|
| 手動新增 | Manual Input | 姓名、公司、職稱、LinkedIn URL（使用者貼上）、認識情境 |
| 官方匯出 Connections | Authorized Data Export | name、profile URL、connection date（**2026-12-20 起不再含 email、公司、職稱**） |
| 官方匯出 Invitations | Authorized Data Export | 已送/已收邀請與訊息 |
| 官方匯出 Premium Connection Notes | Authorized Data Export | 若使用者曾有 Premium |
| 活動名單 | Manual Input | 使用者在活動後手動記下的人 |

**不使用：** 任何 LinkedIn 頁面抓取、第三方 enrichment API（多半來源不明）、Messages 匯出的大量第三方對話內容（預設不匯入；若匯入只存 `private/`，且不得送外部 LLM）。

### 5.2 Schema 草案（SQLite，手寫 SQL）

```sql
CREATE TABLE contacts (
  id INTEGER PRIMARY KEY,
  full_name TEXT NOT NULL,
  linkedin_url TEXT,               -- 使用者提供或官方匯出
  company TEXT, title TEXT,        -- 使用者手動維護（匯出 12/20 後不再提供）
  relationship TEXT CHECK (relationship IN ('connection','met_at_event','referral','recruiter','hiring_manager','community','other')),
  source TEXT NOT NULL CHECK (source IN ('manual','linkedin_export','event')),
  tags TEXT,                       -- JSON array
  notes TEXT,
  classification TEXT NOT NULL DEFAULT 'personal' CHECK (classification IN ('personal','confidential')),
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);

CREATE TABLE interactions (
  id INTEGER PRIMARY KEY,
  contact_id INTEGER NOT NULL REFERENCES contacts(id),
  kind TEXT NOT NULL CHECK (kind IN ('invite_sent','invite_accepted','message_sent','message_received','inmail_sent','meeting','event','referral_ask','thank_you')),
  occurred_on TEXT NOT NULL,
  channel TEXT CHECK (channel IN ('linkedin','email','in_person','other')),
  summary TEXT,
  draft_id INTEGER REFERENCES outbound_drafts(id)
);

CREATE TABLE outbound_drafts (
  id INTEGER PRIMARY KEY,
  contact_id INTEGER REFERENCES contacts(id),
  kind TEXT NOT NULL CHECK (kind IN ('connection_note','message','inmail','email','follow_up')),
  subject TEXT, body TEXT NOT NULL,
  char_limit INTEGER,              -- 200 / 300 / NULL
  idempotency_key TEXT NOT NULL UNIQUE,
  approved_at TEXT,                -- 人工核准
  marked_sent_at TEXT,             -- 使用者手動回報「已在 LinkedIn 送出」
  created_at TEXT NOT NULL
);
```

`marked_sent_at` 是使用者回報，不是工具送出——工具中**不存在**任何送出到 LinkedIn 的程式路徑。

### 5.3 追蹤（follow-up）建議規則（SQL view 即時計算）
| 情境 | 建議時機 | 動作 |
|---|---|---|
| 邀請已送、未接受 | 14 天後 | 提示「考慮撤回或改用 email/活動場合接觸」（不自動撤回） |
| 對方接受邀請、尚未對話 | 2 天內 | 產生感謝+開場訊息草稿 |
| 已發訊息未回 | 7 天後一次；再無回應則停止 | 產生一則簡短 follow-up 草稿；最多 1 次追蹤（避免 spam） |
| 會議/咖啡聊後 | 24 小時內 | 感謝訊息草稿 + 記錄學到的資訊 |
| 推薦/內推後 | 職缺狀態變更時 | 更新告知草稿 |
| 長期關係維護 | 90 天無互動的 A 級聯絡人 | 建議分享一篇相關文章或恭喜對方近況（使用者自行確認近況） |

---

## 6. 社群與活動探索

### 6.1 原則
- 活動資料只來自：官方活動頁（使用者或工具使用者核准的固定清單）、使用者手動新增。
- 不爬 LinkedIn Events；Meetup API 需 **Meetup Pro 訂閱**且「Pro subscription does not guarantee approval」，到期自動撤銷 → 不採用。`PARTIALLY VERIFIED`（Meetup Help Center）
- 抓取公開活動頁時遵守 robots.txt 與網站條款；只抓使用者指定的 URL；結果視為 untrusted data（不得觸發任何動作）。

### 6.2 目標活動清單（與 MongoDB DBA / data engineering 方向相關）

> Current 與 Data + AI Summit 的官方入口 URL 是依品牌慣例填寫，本次未實際開啟驗證（`UNVERIFIED`）；實作前請確認。

| 活動 | 主辦 | 官方入口 | 2027 日期狀態 | 備註 |
|---|---|---|---|---|
| MongoDB.local（多城市巡迴） | MongoDB | https://www.mongodb.com/events/mongodb-local | UNKNOWN（官方頁 2026-12-06 搜尋顯示 SF 1/15 場次，年份需使用者確認） | 適合認識 MongoDB 生態系的公司與 DBA/SRE |
| Current（data streaming，原 Kafka Summit 品牌整合） | Confluent | https://current.confluent.io | UNKNOWN（第三方稱 2026 有 London 5 月、SF 11 月場次；2027 未公布） | Kafka Summit 已併入 Current（`UNVERIFIED` 時間點） |
| Data + AI Summit | Databricks | https://www.databricks.com/dataaisummit | UNVERIFIED：2027-06-21–24，San Francisco（僅第三方活動目錄） | 需到官方頁確認 |
| 本地 Meetup（台北 MongoDB User Group、資料工程社群等） | 社群 | meetup.com / 各社群頁 | — | 使用者手動新增 |
| 線上社群（MongoDB Community Forums、Confluent Community Slack 等） | 官方 | 各官方網站 | — | 純手動追蹤 |

### 6.3 活動流程（Assisted Manual Workflow）
1. 活動前：工具列出講者/贊助公司 → 使用者勾選感興趣的 → 產生「會前準備卡」（對方公開演講主題、可聊的問題）。
2. 活動中：手機快速記錄（姓名、公司、聊了什麼）→ 存入 `contacts`（source = `event`）。
3. 活動後 24 小時內：每位新聯絡人產生一則 ≤200/300 字元的連線 note 草稿（引用具體對話內容）→ 使用者核准 → 使用者在 LinkedIn 手動送出 → 回到工具點「已送出」。
4. 活動後可選：產生一篇技術心得貼文草稿（只寫使用者真實參與的 session 與心得）→ 經 approval 後透過 Posts API 發布（見 `LINKEDIN_API_FEASIBILITY.md`）。

---

## 7. 不做的事（明確清單）
- 自動送出連線邀請、訊息、InMail、follow-up。
- 自動按讚、留言、分享、互讚群組。
- 讀取/抓取任何 LinkedIn 頁面（含他人 profile、搜尋結果、Events、People Also Viewed）。
- 使用第三方「LinkedIn 自動化」SaaS 或瀏覽器擴充。
- 根據推測的 LinkedIn 上限自動節流發送（因為根本不自動發送）。
- 推論聯絡人的簽證/移民狀態或其他敏感屬性。
