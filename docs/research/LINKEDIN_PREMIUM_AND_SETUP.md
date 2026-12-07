# LinkedIn Premium 方案與 Developer App 設定研究

> 存取日期：2026-12-07｜範圍：單人、本機 FastAPI（Windows）個人職涯助理
> 標記說明：**UNVERIFIED** = 未能在官方來源確認；**解讀** = 依官方文字所做的推論。
> 本文件為 AI 輔助研究草稿，使用前需人工審閱；非法律意見。

## 1. 結論摘要（TL;DR）

| 問題 | 結論 |
|---|---|
| Premium 每月 InMail | Career **5**、Business **15**、All-in-One **30**、Sales Navigator Core **50**、Recruiter Lite **30**（官方 Help）。 |
| 累積上限（rollover） | Career 15、Business 45、All-in-One 90、Sales Navigator 150、Recruiter Lite 120；取消訂閱即歸零。 |
| 價格 | LinkedIn 依國家**在地化定價**，公開頁面未列固定價格 → USD/TWD 皆 **UNVERIFIED**，需登入後查看。 |
| Premium 有 API 嗎？ | **沒有**。Premium 是 UI 功能訂閱；API 存取僅由 Developer Portal 的 Products 授予（**解讀**：官方 Premium 頁面與 Help 均未提及任何 API）。 |
| 發文 API | 需建立 Developer App（**必須選擇一個 LinkedIn Page**）、加入 "Share on LinkedIn" + "Sign In with LinkedIn using OpenID Connect"；scopes `openid profile email w_member_social`。 |
| 自動/排程發文 | **API Terms of Use §3.1(26) 禁止 "Use the Content or the APIs to automate posting on the LinkedIn Services."** → 本專案**不得做排程自動發文**，只能「使用者逐篇按下發佈」或改為人工複製貼上。 |
| Token | Access token 60 天；self-serve app 無 programmatic refresh token，需重新走授權流程。 |

## 2. LinkedIn Premium 方案（個人可購買）

來源：<https://www.linkedin.com/help/linkedin/answer/a545596>、<https://www.linkedin.com/help/linkedin/answer/a543695/inmail-message-credits-and-renewal-process>

### 2.1 方案與功能

| 方案 | 定位 | 主要功能（官方比較表摘錄） | InMail / 月 | 累積上限 |
|---|---|---|---|---|
| Premium Career | 求職、職涯成長 | Private browsing、applicant insights、profile viewer insights、Top Choice job、LinkedIn Learning | 5 | 15 |
| Premium Business | 商務洞察 | Custom button、business insights、Service Page 功能 | 15 | 45 |
| Premium All-in-One | 小型企業（客戶開發 + 招募） | Advanced search、lead recommendations、職缺刊登與 post-boosting credits | 30 | 90 |
| Sales Navigator Core | 銷售開發 | Sales Navigator 介面、lead/account lists、real-time alerts | 50 | 150 |
| Recruiter Lite | 招募 | 招募介面、candidate tracking、job posting | 30 | 120 |

其他：Sales Navigator Advanced（每 user 50 InMail）；Advanced Plus 需透過業務購買；Premium Company Page 為 Page 層級方案。

### 2.2 InMail 規則（官方原文摘錄）

- "You'll receive a new allotment of InMail message credits every month."；Sales Navigator 於每月 1 日更新。
- 累積達上限後不再增加；**取消 Premium 時餘額歸零**。
- Credit-back："Every InMail message that is accepted/declined or responded to directly within 90 days of it being sent is credited back."
- Premium 的 InMail 不能用於 Sales Navigator 或 Recruiter（Help 搜尋結果摘要，未逐字查證：**UNVERIFIED**）。
- 另有 FAQ 提到 Premium InMail credits 90 天到期，與「累積上限」規則的關係不明：**UNVERIFIED**。
- 剩餘額度：InMail 撰寫視窗會顯示；續約日期可在 My Premium 頁查看。

### 2.3 價格

- 官方說明 Premium 定價依國家**在地化**、可能因裝置略有差異、顯示價格可能不含 VAT/GST（<https://premium.linkedin.com/small-business/all-in-one>、Billing Help topic <https://www.linkedin.com/help/linkedin/topic/a58>）。
- premium.linkedin.com 首頁未顯示價格，只提供 free trial 入口。
- 參考值（第三方常見報價，**UNVERIFIED**，勿作為決策依據）：Career 約 USD 30/月、Business 約 USD 60/月、Sales Navigator Core 約 USD 100/月、Recruiter Lite 約 USD 170/月（月繳；年繳較低）。**TWD 價格：UNVERIFIED**。
- 搬到不同幣別國家時，須取消並等帳期結束後重新購買（<https://www.linkedin.com/help/billing/answer/a1340143>）。

### 2.4 使用者如何確認自己的方案

- Premium 帳戶管理（官方 Help 指向）：<https://www.linkedin.com/mypreferences/d/premium-manage-account>（可 Switch plans、看方案）。
- "My Premium" 頁可看訂閱狀態與續約日期（官方 Help 提及）；常見網址 `https://www.linkedin.com/premium/my-premium/`：**UNVERIFIED**。
- 路徑：Me → Settings & Privacy → Account preferences → Subscriptions & payments（選單名稱：**UNVERIFIED**，以實際 UI 為準）。

### 2.5 Premium 與 API

**Premium 不提供任何 API。** 本專案若要讀 Premium 功能（如 Who viewed your profile、applicant insights），只能人工在 UI 查看或由使用者手動匯出，不得爬蟲（違反 User Agreement；本研究未逐字引用 User Agreement 條文：**UNVERIFIED**）。

## 3. LinkedIn Developer App 設定（代表會員發文）

### 3.1 建立 App 與 LinkedIn Page 要求

來源：<https://www.linkedin.com/help/linkedin/answer/a548360>

- 官方："For certain functionality and products, you're required to associate your app with a LinkedIn Page." 且 **individual-developer API products 需先選擇 default Page 才能建立 app**。
- 驗證：Page 的 **super admin** 需於 30 天內核准（若你自己就是 Page super admin，可自行核准）。
- 沒有 Page 可自行建立；App 建立後**不能轉移到其他 Page**。
- 最低可行選項：
  1. 建立一個自己擔任 super admin 的小型 LinkedIn Page（例如個人品牌/side project 名義）→ 建 App → 自行核准驗證。**這是最乾淨的做法。**
  2. 使用現任公司 Page：需公司 Page admin 核准，且會讓公司看到此 App → **不建議**（個人求職工具不應綁公司）。
- 建立 Page 的資格條件（帳號年齡、connections 數等）：**UNVERIFIED**。

### 3.2 Products 與 Scopes

| Product | Scopes | 用途 |
|---|---|---|
| Sign In with LinkedIn using OpenID Connect | `openid`、`profile`、`email` | 取得 ID token 與 `sub`（會員識別碼） |
| Share on LinkedIn | `w_member_social` | "Required to create a LinkedIn post on behalf of the authenticated member." |

- 兩者皆為 self-serve product，在 App 的 Products 頁加入（<https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/share-on-linkedin>、<https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/sign-in-with-linkedin-v2>）。
- 多個 scope 須一次全部同意；更改 scope 後先前 token 全部失效。
- `GET https://api.linkedin.com/v2/userinfo` 回傳 `sub`、`name`、`email` 等；發文的 author 為 `urn:li:person:{id}`（Share 文件指向 OIDC 頁取得 Person URN；以 `sub` 當 `{id}` 為一般做法，**UNVERIFIED** 是否所有情況皆一致——discovery 文件標示 `subject_types_supported: pairwise`）。
- `r_member_social`（讀取自己的貼文）為 restricted，僅 approved users → 本專案**無法用 API 讀回自己的貼文成效**。

### 3.3 OAuth 2.0（3-legged）與 Redirect URL

來源：<https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow>

- 授權：`GET https://www.linkedin.com/oauth/v2/authorization`；換 token：`POST https://www.linkedin.com/oauth/v2/accessToken`（需 `client_secret`）。
- Redirect URL 規則（官方）：
  - 須為**絕對 URL**；
  - query 參數會被忽略；
  - 不可含 `#`；
  - `redirect_uri` "must match one of the Redirect URLs defined in your application configuration"（**精確比對，含 port**）。
  - 文件寫 "Add the redirect (callback) URL via HTTPS"。
- `http://127.0.0.1:<port>` 或 `http://localhost:<port>` 是否被接受：**UNVERIFIED**（官方未明文允許或禁止；社群經驗多為 localhost http 可用於開發）。實作建議：固定 port（如 `http://localhost:8765/auth/linkedin/callback`）並登錄於 App；若被拒，改用本機自簽 HTTPS。
- Authorization code 有效 30 分鐘；必須驗證 `state` 防 CSRF。
- PKCE：錯誤訊息提及 "code verifier"，但 self-serve web app 是否支援 PKCE 取代 `client_secret`：**UNVERIFIED** → 以 confidential client（本機 FastAPI 持有 secret，存在環境變數或 Windows Credential Manager）實作。

### 3.4 Token 壽命

- "Currently, all access tokens are issued with a 60-day lifespan."（`expires_in` = 5184000）
- "Programmatic refresh tokens are available for a limited set of partners." → 一般 self-serve app **沒有 refresh token**。
- 續期：重新導向授權頁；若會員仍登入 linkedin.com 且舊 token 未過期，會**略過同意畫面**直接回到 redirect。→ App 應在 token 剩 7 天內提示使用者重新授權。

### 3.5 API 版本與 Posts API vs ugcPosts

來源：<https://learn.microsoft.com/en-us/linkedin/marketing/versioning>、<https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api>

- 版本化 API base path：`https://api.linkedin.com/rest/`。
- Header：`Linkedin-Version: YYYYMM`（截至 2026-12-07 最新為 `202611`）＋ `X-Restli-Protocol-Version: 2.0.0`。缺 header 或用已 sunset 版本會回錯誤；每版至少支援 1 年（202601 將於 2027-01-15 sunset）。
- **"The Posts API replaces the ugcPosts API."** 新實作一律用 `POST /rest/posts`。舊 `POST /v2/ugcPosts`（Share on LinkedIn 頁面範例）僅作參考。
- Posts API 權限表列出 `w_member_social`："Post, comment, and like posts on behalf of an authenticated member."
- Self-serve 消費者 App 呼叫 `/rest/posts` 的可用性：權限表支持，但官方範例皆為 organization author → 實測確認（**UNVERIFIED**）。

文字貼文範例（author 改為 person）：

```json
POST https://api.linkedin.com/rest/posts
{
  "author": "urn:li:person:{id}",
  "commentary": "貼文內容",
  "visibility": "PUBLIC",
  "distribution": {"feedDistribution": "MAIN_FEED", "targetEntities": [], "thirdPartyDistributionChannels": []},
  "lifecycleState": "PUBLISHED",
  "isReshareDisabledByAuthor": false
}
```

成功回 `201`，post ID 在 `x-restli-id` header。Article 貼文**不會自動抓取 URL 預覽**，需自行提供 title/description/thumbnail。

### 3.6 圖片上傳流程（Images API）

來源：<https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/images-api>、<https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/vector-asset-api>

1. `POST /rest/images?action=initializeUpload`，body `{"initializeUploadRequest": {"owner": "urn:li:person:{id}"}}` → 回 `value.uploadUrl`、`value.image`（`urn:li:image:...`）、`uploadUrlExpiresAt`。
2. **PUT** 二進位檔到 `uploadUrl`，需帶 `Authorization: Bearer` header（Assets API 文件："Use a PUT method to upload the image. The upload call requires a valid OAuth token"）。
3. `POST /rest/posts`，`"content": {"media": {"id": "urn:li:image:...", "altText": "..."}}`。

限制：JPG/GIF/PNG、少於 36,152,320 pixels、GIF ≤ 250 frames；Images API **不支援** `SYNCHRONOUS_UPLOAD`。`w_member_social` 為 write-only，**無法 GET `/rest/images` 確認處理狀態**（versioned gateway）→ 上傳後稍等再發文，或發文失敗時重試。

### 3.7 Rate limit

- Share on LinkedIn（ugcPosts 頁）：Member 每日 150 requests、Application 每日 100,000（UTC 計）。
- API Terms §1.4：預設每日 100,000 calls，不得嘗試超過或規避。

### 3.8 API Terms of Use：自動化 / 排程發文限制

來源：<https://www.linkedin.com/legal/l/api-terms-of-use>（Last revised December 13, 2022）

§3.1 "General Restrictions" 開頭："you agree not to, nor to authorize your Users to, do the following:"

- **(26) "Use the Content or the APIs to automate posting on the LinkedIn Services."**
- (4) 預填內容需明顯告知且 "you give Users the ability to edit such pre-filled content;"
- (3) 不得 "Request or publish information impersonating a Member"。
- (10) 不得用於 "generate mass messages, promotions or offers;"
- §4.1 不得 capture/copy/cache/store Content，僅能儲存提供服務所需期間；§4.4 使用者要求時須立即刪除。

**解讀與設計要求：**

1. **禁止排程/批次自動發文**（例如 cron 每週二 9:00 自動發）。條文沒有「會員發起則例外」的明文。
2. 可接受的最保守設計：App 產生草稿 → 使用者在 UI **編輯並逐篇按下「發佈」**才呼叫 API（屬 Share on LinkedIn 產品的設計用途）。即便如此，是否算 "automate posting" 仍有詮釋空間：**UNVERIFIED**。
3. 零風險替代：App 只產生草稿並複製到剪貼簿，使用者到 linkedin.com 手動貼上發佈 → 甚至不需要 Developer App。**建議 MVP 採此方式**，API 發文列為選配。
4. 不在本機長期快取 LinkedIn 回傳的 Content（只存自己產生的草稿與 post URN）。

## 4. LinkedIn 會員資料匯出（Download your data）

來源：<https://www.linkedin.com/help/linkedin/answer/a1339364/downloading-your-account-data>

- 路徑：Me → Settings & Privacy → Data Privacy → "How LinkedIn uses your data" → **Download your data** → 選擇資料 → Request archive。
- 兩種：
  - 指定類別：數分鐘內 email（部分類別 10 分鐘內、部分最長 48 小時）。
  - **較大的完整 archive："you'll receive an email within 24 hours."**
- 下載連結 **72 小時**內有效；手機無法下載；不含 People You May Know 與 Who's Viewed Your Profile。
- **2026-12-20 起**，Connections 匯出不再包含 connections 的 email、current company、title；保留姓名、profile URL、connection date。
- Archive 內檔名：官方只列類別（Profile、Positions、Connections、Messages、Skills、Education、Certifications…），未列檔名。常見檔名（**UNVERIFIED**，以實際下載為準）：`Profile.csv`、`Positions.csv`、`Education.csv`、`Skills.csv`、`Certifications.csv`、`Connections.csv`、`messages.csv`、`Invitations.csv`、`Endorsement_Received_Info.csv`、`Recommendations_Received.csv`、`Languages.csv`、`Projects.csv`、`Job Applications/` 資料夾。
- 本專案匯入器應**以欄位名稱偵測**，不要硬編檔名；匯入後的資料屬本人個資，依隱私規則僅能交給本機 Ollama 處理。

## 5. 參考來源（存取日期 2026-12-07）

- InMail credits：<https://www.linkedin.com/help/linkedin/answer/a543695/inmail-message-credits-and-renewal-process>
- Free vs Premium：<https://www.linkedin.com/help/linkedin/answer/a545596>
- Premium 首頁：<https://premium.linkedin.com/>
- Premium All-in-One（在地化定價說明）：<https://premium.linkedin.com/small-business/all-in-one>
- Changing currencies：<https://www.linkedin.com/help/billing/answer/a1340143>
- Associate an app with a LinkedIn Page：<https://www.linkedin.com/help/linkedin/answer/a548360>
- Share on LinkedIn：<https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/share-on-linkedin>
- Sign In with LinkedIn (OIDC)：<https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/sign-in-with-linkedin-v2>
- 3-legged OAuth：<https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow>
- Versioning：<https://learn.microsoft.com/en-us/linkedin/marketing/versioning>
- Posts API：<https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api>
- Images API：<https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/images-api>
- Assets API（PUT upload）：<https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/vector-asset-api>
- API Terms of Use：<https://www.linkedin.com/legal/l/api-terms-of-use>
- Download your account data：<https://www.linkedin.com/help/linkedin/answer/a1339364/downloading-your-account-data>
