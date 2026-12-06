# LinkedIn API 可行性研究（個人自助開發者 App）

- 研究日期：2026-12-06
- 範圍：單一使用者、自助（self-serve）、**無 partner 身分**的 LinkedIn developer app
- 狀態標記：`VERIFIED`（官方文件直接確認）/ `PARTIALLY VERIFIED`（官方文件間接支持或部分確認）/ `UNVERIFIED`（僅第三方來源）/ `UNKNOWN`（找不到可靠來源）
- 所有來源詳見 [`research/sources/linkedin.md`](../../research/sources/linkedin.md)
- 本文件為研究結論，**尚未建立任何 developer app、未做任何真實 API 呼叫**。文中所有範例來自官方文件，不是實測結果（mock success ≠ real integration success）。

---

## 1. Executive Summary（結論與建議）

**一句話結論：** 自助個人 app 可以「以本人身分發文」（文字、圖片、文件 PDF/PPT/DOC、影片、文章連結），但**拿不到任何數據分析、拿不到 refresh token、讀不回自己的貼文列表**。數據回收必須走「手動輸入」或「官方資料匯出」路線。

| # | 建議 | 理由 |
|---|------|------|
| R1 | 只申請兩個 self-serve product：**Sign In with LinkedIn using OpenID Connect**（`openid profile`，`email` 可省略）+ **Share on LinkedIn**（`w_member_social`）。 | 這是官方列出的唯一 Open Permissions（Getting Access 頁）。`VERIFIED` |
| R2 | 發文使用 versioned **Posts API**（`POST https://api.linkedin.com/rest/posts`）+ `Linkedin-Version: YYYYMM` + `X-Restli-Protocol-Version: 2.0.0`；不要新寫 legacy `v2/ugcPosts`。 | 官方註明「The Posts API replaces the ugcPosts API」。Share on LinkedIn 舊頁面仍示範 ugcPosts（2023 更新），但新程式應走 `/rest/posts`。`VERIFIED` |
| R3 | `Linkedin-Version` 存成設定值，**每年至少升級一次**；預設釘選在最新版（2026-12-06 時為 `202611`）。 | 每個版本至少支援 1 年；202601 將於 2027-01-15 sunset；缺 header 或用已 sunset 版本會直接回錯。`VERIFIED` |
| R4 | 視 access token 為 **60 天一次性**；在 SQLite 記錄 `expires_at`，到期前 7 天提醒使用者重新走一次 OAuth（若使用者仍登入 linkedin.com，同意畫面會被略過）。 | 一般 app 無 programmatic refresh token（僅 approved MDP / 部分 partner）。`VERIFIED` |
| R5 | 排程發文由我們自己做（Windows Task Scheduler 呼叫 CLI），**API 無 schedule 欄位**。 | 建立貼文時 `lifecycleState` 只接受 `PUBLISHED`。`VERIFIED` |
| R6 | 防重複發文：本地 idempotency key + 狀態機（`approved → publishing → published/failed_unknown`），失敗且狀態不明時**不自動重試**，改為請使用者在 LinkedIn 上目視確認後手動標記。 | Posts API 文件沒有任何 idempotency key 機制；自助 app 也沒有 `r_member_social` 可讀回貼文做比對。`VERIFIED`（文件中無此欄位） |
| R7 | 貼文成效（impressions、reactions…）採 **Manual Input**：使用者每週把 LinkedIn 內建 creator analytics 的數字貼到表單；長期可再用官方「Download your data」匯出的 Shares/Comments/Reactions 檔做對帳。 | `r_member_postAnalytics` 屬 Community Management API，僅開放給「registered legal organizations for commercial use cases」。個人無法申請。`VERIFIED` |
| R8 | 不申請 Community Management API、不申請 Member Data Portability API（後者只開放 EEA + 瑞士會員，台灣不符）。 | `VERIFIED` |
| R9 | 每日呼叫量極低（每篇貼文 ≈ 1–3 次呼叫），遠低於 Share on LinkedIn 文件列的 member 150 次/日；仍需處理 429。 | `VERIFIED`（數字取自 Share on LinkedIn 頁，標準 rate limit 一般不公開、需到 Developer Portal Analytics 查） |
| R10 | LinkedIn Premium 對 API 權限**沒有影響**，不要因為 API 需求而升級 Premium。 | 官方 permission/product 文件完全以 app 申請的 product 決定權限，未提及會員訂閱等級。`PARTIALLY VERIFIED`（官方未明文否認，但所有權限表都與 Premium 無關） |

---

## 2. 能力總表

| Capability | API / Product | Access tier | Status | Source URL | Notes |
|---|---|---|---|---|---|
| 登入、取得自己的 `sub`/姓名/頭像 | Sign In with LinkedIn using OpenID Connect（`openid`, `profile`） | self-serve | VERIFIED | https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/sign-in-with-linkedin-v2 ; https://learn.microsoft.com/en-us/linkedin/shared/authentication/getting-access | `GET https://api.linkedin.com/v2/userinfo`；ID token 為 RS256 JWT；discovery：`https://www.linkedin.com/oauth/.well-known/openid-configuration` |
| 取得 email | 同上（`email`） | self-serve | VERIFIED | 同上 | `email`/`email_verified` 為 optional，可能不回傳。本工具不需要，建議不申請（最小權限）。 |
| 以本人身分發文字貼文 | Share on LinkedIn（`w_member_social`）+ Posts API | self-serve | VERIFIED | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api | 201 + `x-restli-id` header 回傳 `urn:li:share:…` 或 `urn:li:ugcPost:…` |
| 圖片貼文 | Images API（`/rest/images?action=initializeUpload`） | self-serve（`w_member_social`） | VERIFIED | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/images-api | JPG/GIF/PNG，< 36,152,320 pixels，GIF ≤ 250 frames；`w_member_social` 為 write-only，無法 GET `/rest/images`（versioned） |
| 多圖貼文 | MultiImage API | self-serve（推定） | PARTIALLY VERIFIED | Posts API 頁內容類型表 | Organic MultiImage = Yes；未逐頁確認 member 權限細節 |
| 文件貼文（PDF/PPT/DOC 輪播） | Documents API | self-serve（`w_member_social`） | VERIFIED | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/documents-api | ≤ 100MB、≤ 300 頁；PPT/PPTX/DOC/DOCX/PDF |
| 影片貼文 | Videos API | self-serve（`w_member_social`） | VERIFIED | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/videos-api | MP4，3 秒–30 分鐘，75KB–500MB（feed 規格）；4MB 分段上傳 + `finalizeUpload` |
| 文章/連結貼文 | Posts API `content.article` | self-serve | VERIFIED | Posts API 頁 | **API 不會自動抓取 URL 預覽**；必須自行提供 title/description/thumbnail（thumbnail 用 Images API 上傳） |
| 投票貼文 | Poll API | self-serve（推定） | PARTIALLY VERIFIED | Posts API 頁 | 未逐頁確認 |
| 編輯貼文文字 | Posts API `PARTIAL_UPDATE` | self-serve（推定可用於自己的貼文） | PARTIALLY VERIFIED | Posts API 頁 | 文件列 commentary 可更新；未確認 `w_member_social` 單獨是否足夠 |
| 刪除貼文 | Posts API `DELETE` | self-serve（推定） | PARTIALLY VERIFIED | Posts API 頁 | 刪除為 idempotent（已刪除再刪回 204） |
| 讀回自己的貼文列表 / 單篇 | Posts API `q=author`（`r_member_social`） | **not available**（closed） | VERIFIED | Posts API 頁；Community Management Overview FAQ #6 | 「`r_member_social` is a closed permission. We're not accepting access requests at this time」 |
| 原生排程發文 | — | **not available** | VERIFIED | Posts API 頁 | 建立時 `lifecycleState` 只接受 `PUBLISHED`；無 scheduledAt 類欄位 |
| Idempotency key | — | **not available** | VERIFIED（文件中不存在） | Posts API 頁 | 只有 409 CONFLICT「write conflict, retry」，不是 idempotency 機制 |
| 單篇/彙總貼文成效 | `memberCreatorPostAnalytics`（`r_member_postAnalytics`） | **partner-only**（Community Management API，限註冊法人、商業用途） | VERIFIED | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/members/post-statistics ; https://learn.microsoft.com/en-us/linkedin/marketing/community-management-app-review | 指標：IMPRESSION、MEMBERS_REACHED、RESHARE、REACTION、COMMENT、POST_SAVE、POST_SEND、LINK_CLICKS、PREMIUM_CTA_CLICKS、FOLLOWER_GAINED_FROM_CONTENT、PROFILE_VIEW_FROM_CONTENT（202604+） |
| 追蹤者數 | `memberFollowersCount`（`r_member_profileAnalytics`） | **partner-only** | VERIFIED | https://learn.microsoft.com/en-us/linkedin/marketing/community-management/members/follower-statistics | 同屬 Community Management API |
| 個人檔案瀏覽者數、搜尋曝光 | `r_member_profileAnalytics` 描述涵蓋「profile viewers, followers, search appearances」 | **partner-only** | PARTIALLY VERIFIED | https://learn.microsoft.com/en-us/linkedin/marketing/increasing-access | 權限描述提到，但未找到 profile viewers 的公開 endpoint 文件 |
| 留言/按讚（API） | `w_member_social` 描述含 comment/like；`w_member_social_feed` 屬 CMA | self-serve 技術上可能 | PARTIALLY VERIFIED | Getting Access；Increasing Access | **本專案硬規則禁止自動化留言/按讚**，不實作 |
| Programmatic refresh token | OAuth refresh grant | **partner-only**（approved MDP partners / limited set of partners） | VERIFIED | https://learn.microsoft.com/en-us/linkedin/shared/authentication/programmatic-refresh-tokens ; authorization-code-flow 頁 | 一般 app 只能重走授權流程 |
| 連線清單、訊息、InMail 發送 | — | **not available**（無對應 open API） | VERIFIED（Getting Access 無此權限） | Getting Access | 也受專案硬規則禁止 |
| 個人資料完整匯出 | 「Download your data」（網站設定） | 使用者本人手動 | VERIFIED | https://www.linkedin.com/help/linkedin/answer/a1339364/accessing-your-account-data | 見 §9 |
| Member Data Portability API（DMA） | Member Data Portability (Member) | **not available from Taiwan**（僅 EEA + 瑞士） | VERIFIED | https://learn.microsoft.com/en-us/linkedin/dma/member-data-portability/member-data-portability-member | 見 §10 |
| Premium 影響 API 權限 | — | 無影響 | PARTIALLY VERIFIED | Getting Access；Increasing Access | 權限只由 app 的 product 決定 |

---

## 3. 產品與 Scope 細節

### 3.1 Open Permissions（官方原表，Getting Access 頁）

| Product | Permission | 說明 |
|---|---|---|
| Sign in with LinkedIn using OpenID Connect | `profile` | 姓名、headline、照片 |
| Sign in with LinkedIn using OpenID Connect | `email` | 主要 email |
| Share on LinkedIn | `w_member_social` | 「Post, comment and like posts on behalf of an authenticated member」 |

`openid` 雖未列在該表，但 OIDC 頁說明它是「Required to indicate the application wants to use OIDC」。`VERIFIED`

### 3.2 受限 / 關閉的 scope

- `r_member_social`：**restricted, approved users only**（Posts API 頁）；Community Management FAQ 明確說 **closed，不接受申請**。`VERIFIED`
- `r_member_postAnalytics`、`r_member_profileAnalytics`、`w_member_social_feed`：只在 Community Management API 中授予。`VERIFIED`
- `r_basicprofile`、`r_1st_connections_size`：Advertising API / CMA。`VERIFIED`
- Compliance（`r_compliance`/`w_compliance`）：closed。`VERIFIED`
- 舊 `r_liteprofile` / `r_emailaddress`：已由 OIDC 的 `profile`/`email` 取代；官方 OAuth 頁的範例 scope 仍寫 `liteprofile emailaddress`（舊範例），**不要照抄**。`PARTIALLY VERIFIED`

### 3.3 Community Management API 能否以個人申請？

不能。App Review 頁原文：

> "At this time, our Community Management APIs are only available to **registered legal organizations for commercial use cases only**."
> "Personal email addresses won't pass the vetting process."

另需：LinkedIn Page super admin 驗證 app、商業 email 驗證、組織網站與隱私政策；Standard tier 還要錄製 screencast。Development tier 限 500 calls/app/日、100 calls/member/日，且 12 個月內須完成整合。`VERIFIED`

> 結論：即使使用者在雇主或自營公司名下，也不應為了個人工具以公司名義申請（違反「商業用途」前提，也有把雇主扯進來的風險）。**不建議**。

### 3.4 Marketing Developer Platform / Advertising API

Advertising API 需審核，主要用於廣告管理；它也授予 `w_member_social`，但對本專案毫無額外價值。Programmatic refresh token 文件寫明「supports programmatic refresh tokens for all approved Marketing Developer Platform (MDP) partners」——這是唯一明確能拿 refresh token 的路徑，但門檻同樣是組織/商業。`VERIFIED`

---

## 4. OAuth 2.0 三方授權流程（3-legged, Authorization Code Flow）

來源：https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow（ms.date 2025-11-10，updated 2026-05-15）`VERIFIED`

### Step 0：Developer Portal 設定（使用者本人執行）
1. 在 https://www.linkedin.com/developers/apps 建立 app（**需關聯一個 LinkedIn Company Page**——這是 developer portal 的既有要求；個人使用者常見做法是建一個自己的 Page。`PARTIALLY VERIFIED`，DMA 文件提到「A LinkedIn Company Page is required to create the app」）。
2. Products 分頁加入 *Sign In with LinkedIn using OpenID Connect* 與 *Share on LinkedIn*。
3. Auth 分頁新增 redirect URL。規則：必須為絕對 URL、query 參數會被忽略、不得含 `#`。官方文件要求「via HTTPS」。
   - 本工具跑在本機：`http://localhost:<port>/auth/linkedin/callback` 是否被接受 **UNKNOWN**（官方只寫 HTTPS；社群常見 localhost 可用，但未經官方確認）。若被拒，可改用官方 token generator 手動取得 token（見下方）。
4. Client Secret 存放於 `private/` 或 Windows Credential Manager，**不得 commit、不得放 URL**。

### Step 1：導向授權頁

```http
GET https://www.linkedin.com/oauth/v2/authorization
    ?response_type=code
    &client_id={your_client_id}
    &redirect_uri={url-encoded callback}
    &state={random, hard-to-guess, stored server-side}
    &scope=openid%20profile%20w_member_social
```

- 多個 scope 時使用者必須全部同意，不能部分勾選。
- 若使用者已授權過且未過期，會**跳過同意畫面**直接 redirect（這就是「refresh」的官方做法）。
- 成功：`{redirect_uri}?code=...&state=...`，**code 有效 30 分鐘**。必須比對 `state`，不符應回 401。
- 失敗：`error=user_cancelled_login` 或 `user_cancelled_authorize`，附 `error_description`、`state`。

### Step 2：以 code 換 token

```http
POST https://www.linkedin.com/oauth/v2/accessToken
Content-Type: application/x-www-form-urlencoded

grant_type=authorization_code
&code={authorization_code}
&client_id={client_id}
&client_secret={client_secret}
&redirect_uri={same callback}
```

回應（官方範例）：

```json
{
  "access_token": "AQUvlL_DYEzvT2wz1QJiEPeLioeA",
  "expires_in": 5184000,
  "scope": "r_basicprofile"
}
```

- `expires_in` = 5,184,000 秒 = **60 天**；「Currently, all access tokens are issued with a 60-day lifespan」。`VERIFIED`
- token 長度約 500 字元，官方建議欄位至少容納 1000 字元。
- 若以**不同 scope** 再授權，先前所有 access token 都會失效。
- 使用 OIDC 時同時會拿到 `id_token`（JWT），可用 `jwks_uri` 驗章。

### Step 3：取得 Person URN

```http
GET https://api.linkedin.com/v2/userinfo
Authorization: Bearer {access_token}
```

回應中的 `sub` 作為 `urn:li:person:{sub}` 作者 URN。`PARTIALLY VERIFIED`（Share on LinkedIn 頁說「See Sign In with LinkedIn using OpenID Connect to see how to retrieve the Person URN」，但未直接寫出 `sub` = person id 的等式；實作時需第一次真實呼叫後確認）。

### Step 4：Token 續期

- 自助 app **沒有** refresh token。官方：「Programmatic refresh tokens are available for a limited set of partners.」
- 續期方式：重新導向授權頁；若使用者仍登入 linkedin.com 且舊 token 未過期，畫面會被跳過。
- 備案：Developer Portal 的 **OAuth Token Generator**（https://www.linkedin.com/developers/tools/oauth/token-generator）可手動產生 token，貼進本工具。

### OAuth 錯誤碼（官方表節錄）
| Endpoint | HTTP | 訊息 | 對策 |
|---|---|---|---|
| /authorization | 401 | Redirect_uri doesn't match | 檢查 Auth 分頁的 redirect URL |
| /authorization | 401 | Invalid scope | scope 未授予 app（例如誤加 `r_member_social`） |
| /accessToken | 400 | invalid_redirect_uri … authorization code expired | code 已過期（30 分鐘）→ 重走 Step 1 |
| /accessToken | 401 | authorization code not found | code 無效 |

---

## 5. Posts API 最小範例（官方文件）

共同 headers（所有 `/rest/*` 呼叫）：

```http
Authorization: Bearer {access_token}
Linkedin-Version: 202611
X-Restli-Protocol-Version: 2.0.0
Content-Type: application/json
```

### 5.1 文字貼文

```http
POST https://api.linkedin.com/rest/posts
```
```json
{
  "author": "urn:li:person:{sub}",
  "commentary": "Sample text Post",
  "visibility": "PUBLIC",
  "distribution": {
    "feedDistribution": "MAIN_FEED",
    "targetEntities": [],
    "thirdPartyDistributionChannels": []
  },
  "lifecycleState": "PUBLISHED",
  "isReshareDisabledByAuthor": false
}
```

回應：`201 Created`，header `x-restli-id: urn:li:share:6844785523593134080`（或 `urn:li:ugcPost:...`）。Body 無內容。

> 官方範例的 `author` 是 `urn:li:organization:5515715`；換成 `urn:li:person:{id}` 是依 `w_member_social` 權限描述與 Images/Documents API「member URN owners」規則推得。`PARTIALLY VERIFIED`

### 5.2 圖片貼文（三步驟）

**(a) 初始化上傳**
```http
POST https://api.linkedin.com/rest/images?action=initializeUpload
```
```json
{ "initializeUploadRequest": { "owner": "urn:li:person:{sub}" } }
```
回應（200）：
```json
{
  "value": {
    "uploadUrlExpiresAt": 1650567510704,
    "uploadUrl": "https://www.linkedin.com/dms-uploads/C4E10AQFoyyAjHPMQuQ/uploaded-image/0?ca=vector_ads&cn=uploads&sync=0&v=beta&ut=08zHQjMjAOLqc1",
    "image": "urn:li:image:C4E10AQFoyyAjHPMQuQ"
  }
}
```

**(b) 上傳二進位**（官方範例以 curl `--upload-file`）
```bash
curl -i --upload-file ./diagram.png -H "Authorization: Bearer {token}" "{uploadUrl}"
```

**(c) 建立貼文**
```json
{
  "author": "urn:li:person:{sub}",
  "commentary": "test strings!",
  "visibility": "PUBLIC",
  "distribution": {
    "feedDistribution": "MAIN_FEED",
    "targetEntities": [],
    "thirdPartyDistributionChannels": []
  },
  "content": {
    "media": {
      "altText": "testing for alt tags",
      "id": "urn:li:image:C5610AQFj6TdYowm17w"
    }
  },
  "lifecycleState": "PUBLISHED",
  "isReshareDisabledByAuthor": false
}
```
回應：`201 Created` + `x-restli-id`。

注意：
- `SYNCHRONOUS_UPLOAD` 不支援；上傳後 image 可能仍在 `PROCESSING`。由於 `w_member_social` 無法 GET `/rest/images`，**無法輪詢狀態**——實務上需加短暫延遲後再建立貼文，失敗則回報（`UNVERIFIED` 最佳延遲值，需實測）。
- `altText` 最長 4,086 字元，建議 < 120 字元。

### 5.3 文件貼文（PDF 輪播）
同樣流程：`POST /rest/documents?action=initializeUpload` → 上傳 → `content.media.id = urn:li:document:...`，並給 `title`（如 `"Example.pdf"`）。≤ 100MB、≤ 300 頁。`VERIFIED`

### 5.4 Posts API 錯誤碼（官方表）
| HTTP | Code | 本工具處理 |
|---|---|---|
| 400 | `FIELD_LENGTH_TOO_LONG` | commentary 過長 → 回草稿編輯；常見說法上限 3,000 字元（`UNVERIFIED`，官方 Posts API 頁未寫數字） |
| 400 | `MISSING_FIELD` / `INVALID_VALUE_FOR_FIELD` / `INVALID_URN_*` | 程式 bug，不重試 |
| 401 | `EMPTY_ACCESS_TOKEN`（及 token 過期） | 標記 token 失效，提醒重新授權 |
| 403 | `ACCESS_DENIED` | scope 不足 |
| 409 | `CONFLICT` | 官方建議重試——但見 §7，對「建立貼文」**不自動重試** |
| 422 | `UNPROCESSABLE_ENTITY` | 不重試 |
| 429 | `TOO_MANY_REQUESTS` | 延後到隔天 UTC 00:00 後 |
| 500/503 | | 狀態不明 → `failed_unknown`，人工確認 |

---

## 6. Versioning 與 Sunset

來源：https://learn.microsoft.com/en-us/linkedin/marketing/versioning（updated 2026-11-16）`VERIFIED`

- Header：`Linkedin-Version: YYYYMM`（例：`202611`）。base path `https://api.linkedin.com/rest/`。
- 每月發布新版本；「supported and stable for a **minimum of one year** before sunset」。
- 2026-12-06 的最新版：**November 2026 = `202611`**。
- 所有 Marketing 文件頁頂部警告：「Marketing Version **202601** will be sunset on **January 15, 2027**」。
- 不帶 version header → 錯誤；帶已 sunset 的版本 → 錯誤（不會自動套用最新版）。
- LinkedIn 保留在支援期內為安全/隱私/重大 bug 發布 breaking patch 的權利。
- 已知 breaking change 例子：`memberCreatorPostAnalytics` 在 202605 把 `metricType` 從 object 改成 string（顯示版本升級時需跑測試）。

**設計建議：** `LINKEDIN_API_VERSION` 放設定檔；provider 啟動時若版本距今 > 10 個月就在 UI 警告；升級時先跑 mock 合約測試再手動做一次真實發文驗證。

Legacy 端點：`/v2/ugcPosts`、`/v2/assets?action=registerUpload` 仍見於 Share on LinkedIn 舊頁（2023），且不需 version header。官方新文件聲明 Posts API 取代 ugcPosts、Images/Videos API 取代 Assets API。Legacy 端點的正式退場日期 **UNKNOWN**。

---

## 7. 冪等性與防重複發文

**事實：** Posts API 沒有 idempotency key、client request id 或任何去重欄位（全文件檢查無此欄位）。`VERIFIED`。自助 app 也無法用 `r_member_social` 讀回自己的貼文比對。

**設計（符合專案硬規則「approved_at + 每次對外動作一個 idempotency key」）：**

```
draft → approved(approved_at, idempotency_key=uuid4) → publishing(attempt_started_at)
      → published(post_urn from x-restli-id)
      → failed_retryable   (4xx 驗證錯誤/429：確定沒建立)
      → failed_unknown     (timeout / 5xx / 連線中斷：可能已建立)
```

規則：
1. `outbound_actions` 表 `UNIQUE(idempotency_key)`；送出前先以 `UPDATE ... WHERE state='approved'` 原子性地搶到 `publishing`，搶不到就不送。
2. 收到 201 立即寫入 `post_urn`。
3. `failed_unknown` **絕不自動重試**；UI 顯示「請到 LinkedIn 個人頁確認是否已發出」，使用者選「已發出（貼上貼文網址）」或「未發出，允許重送（產生新 key、需重新 approve）」。
4. 429 → 排到下一個 UTC 日。
5. 409 CONFLICT：官方說可重試，但對建立貼文仍視為 `failed_unknown`（保守）。

---

## 8. Rate Limits

- 一般規則：以 24 小時計，**每日 UTC 午夜重置**；分 Application 與 Member 兩種；超過回 429。標準 rate limit **不公開**，需在 Developer Portal → app → Analytics 分頁查（需先打過該 endpoint 一次）。`VERIFIED`
- Share on LinkedIn 頁明列：**Member 150 次/日、Application 100,000 次/日**。`VERIFIED`（注意此頁對應 legacy ugcPosts；`/rest/posts` 的值需在 Portal 確認 → `PARTIALLY VERIFIED`）
- App 超過 75% 配額時 Developer Admin 會收到 email（延遲 1–2 小時，僅 app-level）。
- 本工具：一篇圖片貼文 ≈ 3 次呼叫（initializeUpload、upload、posts），一天發 1–2 篇遠低於限制。

---

## 9. 會員資料匯出（Get a copy of your data / Download your data）

來源：https://www.linkedin.com/help/linkedin/answer/a1339364/accessing-your-account-data `VERIFIED`（2026-12-06 讀取）

- 路徑：**Me → Settings & Privacy → Data Privacy → 「How LinkedIn uses your data」→ Download your data（舊稱 Get a copy of your data）→ 選資料 → Request archive**。行動版不支援。
- 時效：特定類別「within minutes」（官方表題寫 10 分鐘內）；完整封存「within 24 hours」（另一表題寫 48 小時內）；下載連結有效 **72 小時**。
- **重大變更**：官方頁註明「beginning **December 20, 2026**, the connections export will no longer include the email address, current company, and title of connections」，之後只剩 name、profile URL、connection date。→ **若使用者想保留人脈的公司/職稱快照，應在 2026-12-20 前匯出一次**。

與本工具相關的檔案（摘要，完整清單見官方頁）：

| 類別 | 欄位重點 | 本工具用途 |
|---|---|---|
| Profile / Positions / Education / Skills / Certifications / Projects / Publications / Languages / Honors | 個人檔案結構化資料 | 匯入知識庫作為 `verified` 經歷候選（需使用者逐條確認） |
| Shares | 自己發過的貼文、日期、URL、visibility | 對帳：比對 API 發文紀錄，補齊 post URL |
| Comments / Reactions | 自己的留言與反應 | 參與度自我回顧（非貼文成效） |
| Connections | name、profile URL、connection date（12/20 後無公司/職稱/email） | 聯絡人 CRM 初始匯入 |
| Invitations | 已送/已收邀請、訊息 | 追蹤待回覆邀請 |
| Messages | 日期、主旨、內容、profile URL | **含第三方個資，預設不匯入**；若匯入僅存 `private/`，且絕不送外部 LLM |
| Job Applications / Saved Jobs / Job Seeker Preferences / Resume data | 投遞紀錄、職缺 URL | 匯入 job tracker |
| Learning | 課程、完成日期 | 技能證據 |
| Inferences / Ad Targeting / Search Queries | LinkedIn 推論資料 | 不需要 |

**限制：** 匯出**不含貼文 impressions 等成效數據**（官方清單中沒有 analytics 類別）。`VERIFIED`（依清單比對）。另：官方 Connections 匯出說明提醒 CSV/vCard 不支援中文等延伸字元集（`PARTIALLY VERIFIED`，來自 Export connections 說明）。

---

## 10. Member Data Portability API（DMA）

來源：https://learn.microsoft.com/en-us/linkedin/dma/member-data-portability/member-data-portability-member `VERIFIED`

- 依歐盟 Digital Markets Act 提供；Member Snapshot API（時間點全量）+ Member Changelog API（同意後的互動事件，只能查過去 28 天）。
- Scope：`r_dma_portability_self_serve`（官方 token generator 流程）。
- 原文：「At this time, this feature is available **only for LinkedIn members located in the European Economic Area and Switzerland**, so only those members are able to consent and generate an access token.」
- **台灣會員不符資格**。不得以 VPN 或修改所在地規避（屬於 User Agreement 8.2 的「bypass or circumvent any access controls」）。

---

## 11. Premium 是否影響 API？

- 所有 OAuth 權限頁（Getting Access、Increasing Access、Community Management）皆以「app 申請的 product」決定權限，**沒有任何一頁把會員 Premium 訂閱列為條件或加成**。`PARTIALLY VERIFIED`（官方未明文寫「Premium 不影響 API」）。
- 唯一與 Premium 有交集的是 analytics 指標 `PREMIUM_CTA_CLICKS`（Premium 自訂按鈕的點擊數），但它仍需 `r_member_postAnalytics`（partner-only）。
- Sales Navigator 的 API（SNAP）需另外申請 SNAP partner，與個人 Sales Navigator 訂閱無關。`VERIFIED`

---

## 12. 實作對應（給 lead agent）

- `src/copilot/providers/linkedin/`：`LinkedInPublisher` 介面 + `mock` 實作 + `official` 實作（僅 `w_member_social`）。
- 不要寫任何 `analytics` 的 official provider；analytics 一律 `manual`（表單）+ `export_import`（解析官方 zip）。
- Token 儲存：`oauth_tokens(provider, access_token_encrypted, expires_at, scope, obtained_at)`；不存 refresh token 欄位也可，但保留 nullable 以防未來。
- 測試全部用 mock；「真實整合成功」需另行記錄（日期、版本 header、回傳的 post URN）。

## 13. 仍為 UNKNOWN / 需實測項目
1. `http://localhost` redirect URI 是否被 Developer Portal 接受。
2. `/rest/posts` 在只有 `w_member_social` 時的實際 member/app 每日上限（需看 Portal Analytics）。
3. 圖片上傳後建立貼文前需等待多久（無法 GET image 狀態）。
4. `userinfo.sub` 是否可直接組成 `urn:li:person:{sub}`（強烈推定可以，需第一次實測確認）。
5. Legacy `ugcPosts` 的退場日期。
6. 貼文 commentary 的官方字數上限。
