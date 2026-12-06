# LinkedIn 免費版 vs 各付費方案比較

- 研究日期：2026-12-06（所有價格皆為此日期在官方公開頁面上讀到的值）
- 狀態標記：`VERIFIED` / `PARTIALLY VERIFIED` / `UNVERIFIED` / `UNKNOWN`
- 來源清單：[`research/sources/linkedin.md`](../../research/sources/linkedin.md)
- **本文件不假設使用者目前的方案。** 見 §6「使用者如何確認自己的方案」。

---

## 1. Executive Summary

1. **2026 年現行個人/小型企業方案名稱**（官方 premium.linkedin.com 與 Help Center a545596 確認）：**Premium Career、Premium Business、Premium All-in-One、Premium Company Page**；另有 **Sales Navigator（Core / Advanced / Advanced Plus）**、**Recruiter Lite**、**LinkedIn Learning**、**Hiring Pro**（以職缺計）。「All-in-One」確實存在，但官方頁寫「currently available to a limited group / rolling out to select users」。`VERIFIED`
2. **沒有任何一個方案會給 API 存取權。** API 權限只由 developer app 申請的 product 決定（見 `LINKEDIN_API_FEASIBILITY.md` §11）。`PARTIALLY VERIFIED`（官方未明文否認，但權限文件中完全沒有訂閱條件）
3. **對「海外求職 + 技術內容發布」最相關的是 Premium Career**（Top Applicant jobs、Top Choice、AI job-fit insights、365 天 Who viewed、5 InMail/月、LinkedIn Learning）。Business / All-in-One 偏向接案與銷售；Sales Navigator 偏向 B2B 銷售；Recruiter Lite 是招募方工具。
4. **建議：** 不為本工具購買任何方案。若使用者自己想加速求職，可在密集投遞期（例如 1–3 個月）開 Premium Career，結束後取消；本工具應設計成「免費版也能完整運作」，Premium 數據只作為可選的手動輸入。
5. **台灣價格 UNKNOWN**：官方公開頁只列 USD/AUD/CAD/EUR/GBP，且註明實際價格以結帳流程為準、可能未含稅。使用者需登入後在購買頁自行查看 TWD 價格。

---

## 2. 方案總表

> 價格欄：官方公開頁「per license, starting at」估價，可能不含 VAT/GST 與促銷折扣，「subject to change」。檢查日 2026-12-06。

| 方案 | 主要對象 | InMail 每月 / 累積上限 | 月付（USD） | 年付（USD） | 狀態 | 來源 |
|---|---|---|---|---|---|---|
| Basic（免費） | 所有人 | 0 可發送（可**接收**無限 InMail）；個人化邀請 note 最多 5 則、200 字元 | 0 | 0 | VERIFIED | Help a545596、a6239760 |
| **Premium Career** | 求職者 | 5 / 15 | **$39.99** | **$239.88** | VERIFIED（價格來自 premium.linkedin.com/careers/career） | Help a543695；premium.linkedin.com/careers/career |
| Premium Career Duo | 兩人方案 | UNKNOWN（推定同 Career） | $59.98 | $359.88 | PARTIALLY VERIFIED | premium.linkedin.com/careers/career |
| **Premium Business** | 接案者 / 小企業個人品牌 | 15 / 45 | **$69.99** | **$539.88** | VERIFIED（頁面標示最後更新 2026-04-20） | premium.linkedin.com/small-business/business |
| Premium Business Duo | 兩人 | UNKNOWN | $118.98 | $917.98 | PARTIALLY VERIFIED | 同上 |
| **Premium All-in-One** | 小企業（銷售+行銷+招募） | 30 / 90（rollover 3 個月） | **$89.99** | **$899.88** | VERIFIED（limited rollout） | premium.linkedin.com/small-business/all-in-one；Help a543695 |
| **Premium Company Page** | 公司頁面（只有 super admin 可訂） | 不適用（Page 方案） | UNKNOWN（公開頁未列價） | UNKNOWN | PARTIALLY VERIFIED | Help a7474393；compare-plans |
| **Sales Navigator Core** | 個人業務 | 50 / 150 | **$119.99** | **$1,079.88** | VERIFIED | business.linkedin.com/sales-solutions/compare-plans |
| **Sales Navigator Advanced** | 業務團隊 | 50 / 150（per user） | **$159.99** | **$1,799.88** | VERIFIED | 同上 |
| Sales Navigator Advanced Plus | 整合 CRM 的團隊 | 50 | 客製報價 | 客製報價 | VERIFIED | 同上 |
| **Recruiter Lite** | 小型招募 | 30 / 120（每 seat；可加購最多 70/月） | 官方 Help 頁未列；搜尋摘要顯示約 $170/月、$1,680/年（Help a417251 舊版快照） | 同左 | UNVERIFIED（價格）/ VERIFIED（InMail、≤5 seats） | Help a417251；Help a543695 |
| LinkedIn Learning（單獨） | 學習 | — | UNKNOWN | UNKNOWN | PARTIALLY VERIFIED | Help a545596 稱「no one-off course purchases or individual subscriptions. The closest option is Premium Career」 |
| Hiring Pro | 職缺招募 | 5 per job | UNKNOWN | — | PARTIALLY VERIFIED | Help a543695 |

### 其他幣別（官方頁，2026-12-06）

| 方案 | AUD 月/年 | CAD 月/年 | EUR 月/年 | GBP 月/年 |
|---|---|---|---|---|
| Premium Career | A$54.99 / A$323.88 | C$49.99 / C$299.88 | €29.98 / €179.88 | £29.99 / £179.88 |
| Premium Business | A$74.99 / A$599.89 | C$74.99 / C$599.88 | €52.49 / €407.88 | £49.99 / £359.88 |
| Premium All-in-One | A$94.99 / A$995.89 | C$94.99 / C$995.89 | €66.99 / €683.88 | £64.00 / £599.88 |
| Sales Navigator Core | A$154.99 / A$1,499.88 | C$144.99 / C$1,199.88 | €120.99 / €1,088.88 | £94.99 / £959.88 |
| Sales Navigator Advanced | A$189.99 / A$2,159.88 | C$179.99 / C$2,039.88 | €148.21 / €1,693.88 | £130.00 / £1,499.88 |

### 來源衝突紀錄
- 第三方網站（2026）對 Premium Career 列 $29.99 或 $39.99、Business 列 $59.99 或 $69.99；**以官方頁為準**（$39.99 / $69.99）。
- 第三方曾列 Sales Navigator 20 InMail/月；官方 Help a543695 為 50。以官方為準。
- Premium Business 官方頁正文寫 365 天 profile viewer，FAQ 卻寫 90 天——官方自相矛盾，標 `PARTIALLY VERIFIED`。Help a545596 則寫各方案均為 365 天。
- Recruiter Lite 價格：第三方 $119.95–$170/月不等；官方 Help 現行頁面不列價格。`UNVERIFIED`。

---

## 3. 功能比較（官方 Help a545596 + 方案頁）

| 功能 | Free | Career | Business | All-in-One | SN Core | SN Advanced | Recruiter Lite |
|---|---|---|---|---|---|---|---|
| 接收 InMail | ✓（無限） | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 發送 InMail / 月 | — | 5 | 15 | 30 | 50 | 50/user | 30/seat |
| Who viewed your profile | 有限（數量/期間有限，細節 UNVERIFIED） | 365 天 | 365 天（FAQ 寫 90 天，衝突） | 365 天 | ✓ | ✓ | ✓ |
| Private browsing | — | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Applicant insights | — | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Top Applicant jobs / Top Choice jobs | — | ✓ | ✓（Top choice 依 a545596） | ✓ | UNKNOWN | UNKNOWN | UNKNOWN |
| AI-powered insights on job posts（job fit） | — | ✓ | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN |
| Profile writing assistance（AI） | — | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Message proofreader / AI 訊息草擬 | — | ✓ | UNKNOWN | UNKNOWN | Message Assist（SN 功能） | 同左 | UNKNOWN |
| LinkedIn Learning | — | ✓ | ✓ | UNKNOWN | ✓ | **✗**（a545596 明寫不含） | UNKNOWN |
| AI-powered coaching（Learning） | — | ✓ | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN |
| Custom button / business insights / Service Page | — | — | ✓ | ✓ | ✓ | ✓ | ✓ |
| 無限人員搜尋 / 進階篩選 | 有月度商業搜尋上限（UNVERIFIED 細節） | 進階篩選（求職） | ✓ | ✓ | 50+ 篩選 | 50+ 篩選 | 招募專用 |
| 貼文加熱 / 招募 credit | — | — | — | $50 + $50/月 | — | — | — |
| 自動邀請互動者追蹤 | — | — | — | ✓ | — | — | — |
| CRM 整合 / TeamLink / Buyer Intent | — | — | — | — | 部分 | ✓ | — |
| 個人化邀請 note | 5 則、200 字元 | 無限、300 字元 | 無限、300 | 無限、300 | 無限、300 | 無限、300 | 無限、300 |
| **API 存取** | ✗ | ✗ | ✗ | ✗ | ✗（SNAP 需另申請 partner） | ✗ | ✗（RSC 等需 ATS partner） |

「✓」= 官方頁明列；「UNKNOWN」= 官方頁未提及，不代表沒有。

---

## 4. 區域限制
- Premium Business / All-in-One / Company Page：「Offers, eligibility, and availability vary by country」；All-in-One 為 limited rollout。`VERIFIED`
- Recruiter Lite：「not currently available to members in China」。`VERIFIED`
- 台灣是否可購買 All-in-One：`UNKNOWN`（需登入後看是否出現試用按鈕）。
- 台灣定價（TWD）：`UNKNOWN`。官方提醒實際價格以購買流程為準。

## 5. InMail 規則重點（Help a543695）
- 每月重新發放；Sales Navigator 固定每月 1 日發放。
- 累積上限見上表；**取消 Premium 時餘額歸零**；升級方案時 credit 不轉移。
- 對方在 90 天內接受/拒絕/回覆，該 credit 會退回。
- Premium credit 不能用在 Sales Navigator / Recruiter，反之亦然。`PARTIALLY VERIFIED`（來自 Help 搜尋摘要）

## 6. 使用者如何確認自己的方案（請本人操作，不由工具自動讀取）

1. 桌面版 LinkedIn → 右上角 **Me** → **Settings & Privacy**。
2. 左側 **Account preferences** → 區塊 **Subscriptions & payments** → **Premium subscription**（或「Upgrade for Free」表示目前為免費版）。`PARTIALLY VERIFIED`（路徑名稱依 LinkedIn 目前設定頁慣例，介面可能調整）
3. 另一路徑：**Me → Premium features / My Premium** 頁面會顯示方案名稱、續約日、剩餘 InMail credit（Help a6239760 提到可在 My Premium 頁查看 InMail 數量）。
4. 收據：Settings → Subscriptions & payments → **View purchase history**；或從官方「Download your data」中的 **Receipts** 檔案（含購買日期、金額、描述）。
5. 將方案名稱、續約日、幣別與價格**手動填入本工具的 `profile_settings` 表單**；工具不得登入或爬取 LinkedIn 取得此資訊。

## 7. 對本工具的影響
- 工具功能不得依賴任何 Premium 功能；Premium 才有的數據（Who viewed、applicant insights 等）一律為**選填手動輸入**，詳見 `LINKEDIN_PREMIUM_FEATURE_MATRIX.md`。
- 若使用者是免費版：連線邀請 note 每月（或總計，官方未說明週期）僅 5 則、200 字元 → 草稿產生器需提供「200 字元版」與「300 字元版」兩種長度。
