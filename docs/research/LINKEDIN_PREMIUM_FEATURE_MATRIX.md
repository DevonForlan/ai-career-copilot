# LinkedIn Premium 功能矩陣與合規整合設計

- 研究日期：2026-12-06
- 狀態標記：`VERIFIED` / `PARTIALLY VERIFIED` / `UNVERIFIED` / `UNKNOWN`
- 來源清單：[`research/sources/linkedin.md`](../../research/sources/linkedin.md)
- 相關文件：[`LINKEDIN_FREE_PREMIUM_COMPARISON.md`](LINKEDIN_FREE_PREMIUM_COMPARISON.md)、[`LINKEDIN_API_FEASIBILITY.md`](LINKEDIN_API_FEASIBILITY.md)

## 整合分類（每個功能只選一個）

| 代號 | 分類 | 意義 |
|---|---|---|
| 1 | Official API Integration | 自助 app 可用官方 API 取得 |
| 2 | Partner-only API | 官方 API 存在，但僅限審核過的 partner（個人無法申請） |
| 3 | Authorized Data Export | 可經官方「Download your data」取得 |
| 4 | Manual Input | 使用者自行在 LinkedIn 查看後填入本工具表單 |
| 5 | Assisted Manual Workflow | 工具產生草稿/清單/提醒，使用者在 LinkedIn 上手動操作 |
| 6 | Independent Equivalent Implementation | 工具用自己的資料與演算法做出功能等價物，不碰 LinkedIn 付費資料 |
| 7 | Not Available | 沒有合規方式取得 |
| 8 | Unknown | 資訊不足 |

**通則：** 永不爬取、永不以瀏覽器自動化讀取 Premium 頁面、永不繞過付費牆、永不用他人帳號。Premium 數據只能由付費的使用者本人「看完再手動輸入」。

---

## 1. Executive Summary

1. 全部 Premium 功能中，**沒有一項屬於分類 1**（自助官方 API）。有兩項（profile viewers / search appearances 的計數）在官方權限描述中屬分類 2（`r_member_profileAnalytics`，Community Management API，partner-only）。
2. 對求職最有價值的三項——**job fit 評估、Top Applicant 判斷、履歷/求職信協助**——都適合做成分類 6（獨立實作）：用公開 JD + 使用者 `verified` 經歷知識庫自行計算，**免費版使用者也能用**，且分數可解釋、可追溯。
3. **觀測型數據**（Who viewed、search appearances、InMail 回覆率）→ 分類 4（每週手動輸入表單，最少欄位）。
4. **行動型功能**（InMail、Top Choice 標記、私密瀏覽）→ 分類 5（工具給草稿與清單，使用者在 LinkedIn 手動完成）。
5. 不要把 LinkedIn 的 AI 產出（例如 profile writing 建議）直接當事實寫進履歷；所有生成內容仍須對應知識庫 `verified` 紀錄（專案 Truthfulness 規則）。

---

## 2. 功能矩陣

> 「方案」欄依官方 Help a545596、premium.linkedin.com 各方案頁（2026-12-06 讀取）。C = Career、B = Business、A = All-in-One、SN = Sales Navigator Core/Advanced、RL = Recruiter Lite。

| # | 功能 | 包含方案 | 方案資訊狀態 | 分類 | 本工具合規設計 |
|---|---|---|---|---|---|
| 1 | **InMail（發送給非一度人脈）** | C, B, A, SN, RL（免費版只能接收） | VERIFIED | **5** | `outreach` 模組產生 InMail 草稿（主旨+本文，依對象、JD、共同點），經 `approved_at` 後**由使用者複製到 LinkedIn 手動送出**；送出後使用者點「已送出」紀錄日期。工具絕不代送。 |
| 2 | **InMail credits 餘額** | 同上：C 5/15、B 15/45、A 30/90、SN 50/150、RL 30/120（月/上限） | VERIFIED | **4** | 設定頁「本月 InMail 剩餘」手動欄位；工具依剩餘數提示優先順序（例如只剩 2 則時只建議最高匹配職缺的 hiring manager）。credit 退回規則（90 天內被接受/拒絕/回覆即退回）做成提示文字。 |
| 3 | **Who Viewed Your Profile** | C, B, A, SN, RL（365 天）；免費版有限 | VERIFIED（付費 365 天；Business FAQ 寫 90 天有衝突） | **4** | 每週表單：「本週瀏覽人數」「值得注意的瀏覽者（職稱/公司類別，選填）」。只存彙總數字與使用者自填的類別；**不存瀏覽者姓名**（第三方個資最小化），除非使用者主動要加入聯絡人 CRM。 |
| 4 | **Profile analytics（profile views 趨勢）** | 付費方案 365 天；所有會員有基本 creator analytics | PARTIALLY VERIFIED | **4** | 同上表單合併；官方 API 存在（`r_member_profileAnalytics`）但屬分類 2，不可用 → 採 4。 |
| 5 | **Search appearances** | 付費方案（細節 UNKNOWN）；權限描述見 `r_member_profileAnalytics` | PARTIALLY VERIFIED | **4** | 每週手動輸入「搜尋曝光次數」與 LinkedIn 顯示的「搜尋者職稱 Top 3」（若有）。工具計算週變化，並與當週 profile 修改紀錄對照（例如改 headline 後是否上升）。 |
| 6 | **Applicant insights**（申請人數、技能/學歷分佈） | C, B, A, SN, RL | VERIFIED（a545596） | **4** | 職缺卡片上的選填欄位：「申請人數」「LinkedIn 顯示的 top skills」。不強制；缺值不影響評分。 |
| 7 | **Applicant comparison**（你與其他申請人比較） | 曾為 Premium Career 功能；2026 官方頁未單獨列出 | UNKNOWN | **6** | 工具不可能取得他人資料；改為「你 vs JD 要求」的差距分析（技能覆蓋率、年資要求、簽證欄位），明確標示「不是與其他申請人比較」。 |
| 8 | **Top Applicant Jobs**（你可能是強匹配的職缺） | C（官方頁）；B/A UNKNOWN | VERIFIED（Career） | **6** | 自建 `job_fit_score`：以公開 JD 抽取 must-have / nice-to-have，與知識庫 `verified` 技能/經歷比對，輸出分數 + 命中/缺口清單 + 可信度。可另加手動 checkbox「LinkedIn 標示為 Top Applicant」作為參考訊號（分類 4 的輔助）。 |
| 9 | **Top Choice jobs**（把申請標記為首選，讓招募者看到） | C、B、A（a545596 列 Top choice job） | VERIFIED | **5** | 工具依 job_fit_score + 使用者偏好排序，**建議**哪一個職缺值得用 Top Choice（官方有使用次數限制，數量 UNKNOWN）；使用者在 LinkedIn 申請流程中手動勾選，回到工具打勾記錄。 |
| 10 | **AI job match / 「Am I a good fit」/ AI-powered insights on job posts** | Help a1655947：「only available in English for Premium subscribers」；同頁稱另有 job match 功能將開放 Free + Premium（頁面「2 years ago」更新，現況 UNKNOWN）；premium Career 頁列「AI-powered insights on job posts」 | PARTIALLY VERIFIED | **6** | 與 #8 共用引擎；額外產生「如何定位自己」建議，但只能引用 `verified` 經歷。LLM 呼叫只送 JD（公開資料）與非 confidential 的經歷摘要。 |
| 11 | **AI resume & cover letter assistance** | 2024 官方貼文提及；2026 官方 Premium 頁**未列出** | UNVERIFIED（是否仍存在） | **6** | 本工具核心功能：依 JD 從知識庫挑選 verified 經歷，產生 tailored resume / cover letter；每一句可追溯到來源紀錄 ID；禁止虛構數字。 |
| 12 | **AI profile writing assistance**（Headline / About） | C, B, A, SN, RL（a545596「Profile writing assistance」） | VERIFIED | **6** | 工具產生 headline/about 候選（多個長度、英文為主），使用者手動貼到 LinkedIn。可選擇性把 LinkedIn 給的建議文字貼回工具做比較（分類 4 輔助）。 |
| 13 | **Message proofreader / AI 訊息草擬** | C（官方頁）；SN 有 Message Assist | VERIFIED（Career） | **6** | 工具自身的草稿 + 校對（語氣、長度、是否含不實陳述）；與 #1 合併。 |
| 14 | **Company Insights**（員工成長、招聘趨勢、人員流動） | B（「Company growth trends and hiring activity」）；C 有「inside look at companies」（舊資料） | PARTIALLY VERIFIED | **6** | 從公開來源建立公司檔案：公司官網 careers 頁、公開 JD 數量隨時間變化（由本工具職缺來源累積）、公開財報/新聞、工程部落格。另可手動貼上 LinkedIn 顯示的員工數/成長率（分類 4 輔助欄位）。 |
| 15 | **LinkedIn Learning** | C、B、SN Core（SN Advanced 不含）；25,000+ 課程 | VERIFIED | **3** | 官方匯出含 **Learning** 檔（課程名稱、描述、最後觀看、完成日期）→ 匯入作為技能學習證據（仍需使用者確認後才算 `verified`）。學習計畫推薦可直接列 Learning 課程名稱與 URL，由使用者手動觀看。 |
| 16 | **AI-powered coaching with LinkedIn Learning** | C | VERIFIED（方案頁） | **6** | 工具的 interview prep / 學習計畫模組提供同等功能；匯出檔「Learning Coach AI Takeout」可選擇性匯入作為個人紀錄（分類 3 輔助）。 |
| 17 | **Recruiter engagement signals**（招募者是否看過你的申請、是否被瀏覽/下載履歷） | 部分訊號對所有會員顯示於「My Jobs」；Premium 細節 UNKNOWN | UNKNOWN | **4** | 申請追蹤表中加入狀態欄位「LinkedIn 顯示：已檢視 / 已下載 / 無」，使用者手動更新；工具據此建議追蹤（follow-up）時機。 |
| 18 | **Premium search filters**（求職進階篩選、人員搜尋篩選） | C（進階求職篩選）、B/A（無限搜尋+進階篩選）、SN（50+ 篩選） | VERIFIED | **6** | 工具自己的職缺來源（公開 job boards / ATS 公開 API，由其他研究負責）支援地點、遠端、簽證狀態、年資、技術棧篩選。人員搜尋不做（避免任何形式的 LinkedIn 資料收集）。 |
| 19 | **Private browsing**（匿名瀏覽他人檔案） | C, B, A, SN, RL | VERIFIED | **7** | 屬 LinkedIn 站內行為設定，工具無對應功能也不需要。 |
| 20 | **AI-powered people search**（自然語言找人） | 2025 年起對美國 Premium 訂閱者推出（news.linkedin.com） | PARTIALLY VERIFIED | **7** | 不做任何人員搜尋或蒐集；networking 模組只管理使用者自己輸入的聯絡人。 |
| 21 | **AI-powered job search**（自然語言找職缺） | 2025 推出；適用範圍來源衝突（Premium / 美國全部會員 / 即將全體英文使用者） | UNVERIFIED | **6** | 工具的職缺搜尋可接受自然語言條件，轉換為結構化篩選（使用自己的職缺資料庫）。 |
| 22 | **Knowledge share**（Career 比較頁列出，內容不明） | C | PARTIALLY VERIFIED（存在）/ UNKNOWN（內容） | **8** | 待使用者確認功能內容後再評估。 |
| 23 | **Premium Connection Notes**（對人脈加私人筆記） | 付費方案（匯出檔有此類別） | PARTIALLY VERIFIED | **3** | 官方匯出含「Premium Connection Notes」（筆記、建立/編輯日期、對象姓名與 URL）→ 可匯入聯絡人 CRM 的 notes 欄位（存 `private/`）。 |
| 24 | **AI-generated Profile Summary** | 匯出檔中出現「Profile Summary: AI-generated profile summaries」 | PARTIALLY VERIFIED | **3** | 可匯入作為參考文字，但標記為 `unverified`，不得直接用於履歷。 |
| 25 | **Custom button / Service Page / business insights** | B, A, SN, RL | VERIFIED | **7** | 與求職工具無關，不整合。 |
| 26 | **Post boost credits / 自動邀請互動者追蹤 / 每日 prospect 建議** | A | VERIFIED | **7** | 屬付費行銷功能；本工具不涉入（也避免自動邀請類行為）。 |
| 27 | **Creator post analytics**（impressions 等） | 所有會員可在站內看到基本 creator analytics（Help a704175 搜尋摘要）；API 為 partner-only | PARTIALLY VERIFIED | **4** | 每篇貼文發布後第 3 天、第 7 天提醒使用者填 impressions / reactions / comments / reposts / 新追蹤者（官方 API 指標名稱沿用，方便未來若取得 partner 權限可直接替換）。 |

---

## 3. 手動輸入表單最小設計（分類 4 彙整）

`weekly_linkedin_snapshot`（每週一次，全部欄位選填）

| 欄位 | 型別 | 對應功能 |
|---|---|---|
| `week_start` | date | — |
| `plan_name` | enum(Free, Career, Business, All-in-One, SN Core, SN Advanced, Recruiter Lite, Other, Unknown) | 方案（使用者自填） |
| `profile_views_7d` | int | #3/#4 |
| `search_appearances_7d` | int | #5 |
| `top_searcher_titles` | text（≤3 項） | #5 |
| `inmail_credits_remaining` | int | #2 |
| `followers_total` | int | creator analytics |
| `notes` | text | — |

`post_metrics_manual`（每篇貼文，day 3 / day 7）：`post_urn`、`captured_on`、`impressions`、`members_reached`、`reactions`、`comments`、`reshares`、`followers_gained`、`profile_views_from_content`。

原則：
- 每筆都記 `source = 'manual'` 與 `captured_at`；未來若有官方匯出或 API 資料，`source` 不同可並存對帳。
- 不存其他會員的姓名，除非使用者主動加入聯絡人 CRM。
- 依 CLAUDE.md，SQL views 即時計算週變化，不另建彙總表。

## 4. 獨立實作（分類 6）的界線
- 只使用：公開 JD、公司公開資訊、使用者自己輸入/匯出的資料。
- 不使用：任何從 LinkedIn 網頁抓取的資料、他人 Premium 帳號截圖、第三方「LinkedIn 資料庫」服務（多半來自 scraping，違反 User Agreement 8.2，且 Professional Community Policies 明列禁止「sale of scraped data」）。
- UI 文字避免宣稱「等同 LinkedIn Top Applicant」——應寫「本工具的匹配度估計」。
