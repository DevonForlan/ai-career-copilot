# LinkedIn 研究來源清單

所有來源存取日期：**2026-12-06**。僅讀取公開文件/說明/法律/價格頁；未登入、未建立 developer app、未發文、未爬取 linkedin.com 其他頁面。

| URL | Title | Source type | Accessed | What it supports |
|---|---|---|---|---|
| https://learn.microsoft.com/en-us/linkedin/shared/authentication/getting-access | Getting Access to LinkedIn APIs | official doc | 2026-12-06 | Open permissions 只有 `profile`、`email`（OIDC）與 `w_member_social`（Share on LinkedIn）；其他 program 需審核；Compliance closed |
| https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow | LinkedIn 3-Legged OAuth Flow（updated 2026-05-15） | official doc | 2026-12-06 | 授權/換 token 參數、code 30 分鐘、access token 60 天、refresh token 僅 limited set of partners、OAuth 錯誤碼、token generator |
| https://learn.microsoft.com/en-us/linkedin/shared/authentication/programmatic-refresh-tokens | Refresh Tokens with OAuth 2.0 | official doc | 2026-12-06 | Refresh token 僅 approved MDP partners；refresh token 365 天 TTL、access token 60 天 |
| https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/sign-in-with-linkedin-v2 | Sign In with LinkedIn using OpenID Connect | official doc | 2026-12-06 | `openid`/`profile`/`email` scopes、userinfo endpoint 與欄位、discovery document、ID token |
| https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/share-on-linkedin | Share on LinkedIn（updated 2023-12-14） | official doc | 2026-12-06 | `w_member_social`；legacy `/v2/ugcPosts` 與 `/v2/assets?action=registerUpload` 範例；rate limit member 150/日、app 100,000/日 |
| https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api | Posts API（default view li-lms-2026-11） | official doc | 2026-12-06 | Posts API 取代 ugcPosts；必要 headers；內容類型表；`r_member_social` restricted；建立時 lifecycleState 只接受 PUBLISHED；無 schedule/idempotency 欄位；錯誤碼；刪除 idempotent；202601 sunset 2027-01-15 |
| https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/images-api | Image API | official doc | 2026-12-06 | initializeUpload 範例；格式與像素上限；`w_member_social` write-only 無法 GET；圖片貼文範例 |
| https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/documents-api | Documents API | official doc | 2026-12-06 | 100MB / 300 頁；PPT/PPTX/DOC/DOCX/PDF；文件貼文範例 |
| https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/videos-api | Videos API | official doc | 2026-12-06 | MP4、3 秒–30 分、75KB–500MB；4MB 分段上傳；finalizeUpload；Videos API 取代 Assets API |
| https://learn.microsoft.com/en-us/linkedin/marketing/versioning | LMS API Documentation Versioning（updated 2026-11-16） | official doc | 2026-12-06 | `Linkedin-Version: YYYYMM`；每月發布、至少支援 1 年；最新 202611；缺 header 或過期版本回錯 |
| https://learn.microsoft.com/en-us/linkedin/shared/api-guide/concepts/rate-limits | LinkedIn API Rate Limiting | official doc | 2026-12-06 | 每日 UTC 午夜重置；app/member 兩類；429；標準限制不公開，需看 Developer Portal Analytics；75% 警示 email |
| https://learn.microsoft.com/en-us/linkedin/marketing/community-management/community-management-overview | Community Management – Overview | official doc | 2026-12-06 | Member Analytics（post/follower/video statistics）屬 CMA；Development/Standard tier；FAQ：`r_member_social` closed |
| https://learn.microsoft.com/en-us/linkedin/marketing/community-management-app-review | Community Management App Review | official doc | 2026-12-06 | CMA 僅限「registered legal organizations for commercial use cases」；個人 email 不通過；需 Page 驗證、screencast |
| https://learn.microsoft.com/en-us/linkedin/marketing/increasing-access | Increasing Access（updated 2026-10-19） | official doc | 2026-12-06 | 各 product 的 permission 對照；`r_member_postAnalytics`、`r_member_profileAnalytics` 只在 CMA；CMA Dev tier 500/app、100/member 每日 |
| https://learn.microsoft.com/en-us/linkedin/marketing/community-management/members/post-statistics | Member Post Statistics | official doc | 2026-12-06 | `memberCreatorPostAnalytics`、`r_member_postAnalytics`、指標清單、entity/me finder、202605 metricType 格式變更、「not consistent with UI」注意事項 |
| https://learn.microsoft.com/en-us/linkedin/marketing/community-management/members/follower-statistics | Member Follower Statistics | official doc | 2026-12-06 | `memberFollowersCount`、`r_member_profileAnalytics`（描述含 profile viewers、followers、search appearances） |
| https://learn.microsoft.com/en-us/linkedin/dma/member-data-portability/member-data-portability-member | Member Data Portability (Member) | official doc | 2026-12-06 | DMA API；僅 EEA + 瑞士會員；`r_dma_portability_self_serve`；Snapshot / Changelog（28 天） |
| https://www.linkedin.com/help/linkedin/answer/a6214075 | Member portability APIs | official help | 2026-12-06（僅搜尋摘要） | 佐證 DMA API 僅限 EU/EEA 與瑞士 |
| https://www.linkedin.com/help/linkedin/answer/a1339364/accessing-your-account-data | Download your account data | official help | 2026-12-06 | 匯出路徑、時效（分鐘/24h、72h 有效）、完整檔案類別；**2026-12-20 起 Connections 匯出移除 email/公司/職稱** |
| https://www.linkedin.com/help/linkedin/answer/a566336/export-connections-from-linkedin | Export connections from LinkedIn | official help | 2026-12-06（僅搜尋摘要） | Connections 匯出流程；CSV/vCard 不支援延伸字元集 |
| https://www.linkedin.com/legal/user-agreement | User Agreement（effective 2025-11-03） | official legal | 2026-12-06 | §8.2 Don'ts（scraping、繞過限制、bot/自動化加聯絡人/發訊息/互動）、§3.4 |
| https://www.linkedin.com/legal/professional-community-policies | Professional Community Policies | official legal | 2026-12-06 | Be professional（spam、邀請不得推銷、禁止人工灌互動）、Be safe（scraped data 販售）、Be trustworthy（不實內容、合成媒體揭露） |
| https://www.linkedin.com/help/linkedin/answer/a6239760 | Differences between InMail Messages and personalized invitations | official help | 2026-12-06 | 免費 5 則/200 字元；Premium 無限/300 字元；InMail 需 Premium |
| https://www.linkedin.com/help/linkedin/answer/a550555 | Invitation limit reached | official help | 2026-12-06（搜尋摘要） | 被限制後一週恢復、無法購買或縮短；未公布每週數字 |
| https://www.linkedin.com/help/linkedin/answer/a550496/invitation-limits-for-your-linkedin-event | Invitation Limits for Your LinkedIn Event | official help | 2026-12-06（搜尋摘要） | 活動邀請每 admin 每週 1,000 |
| https://www.linkedin.com/help/linkedin/answer/a543695/inmail-message-credits-and-renewal-process | InMail message credits and renewal process | official help | 2026-12-06 | 各方案 InMail 月配額與累積上限（Career 5/15、Business 15/45、All-in-One 30/90、SN Core 50/150、Recruiter Lite 30/120、Hiring Pro 5/job）；取消歸零；90 天內回應退回 |
| https://www.linkedin.com/help/linkedin/answer/a545596 | Difference between free LinkedIn and LinkedIn Premium accounts | official help | 2026-12-06 | 各方案功能清單（含 365 天 Who viewed、SN Advanced 不含 Learning、免費版可接收無限 InMail） |
| https://www.linkedin.com/help/linkedin/answer/a7474393 | Introduction to LinkedIn Premium | official help | 2026-12-06 | 各方案定位；Company Page 方案僅 super admin、逐步開放 |
| https://www.linkedin.com/help/linkedin/answer/a1655947 | AI-powered insights on jobs and professional topics | official help | 2026-12-06 | AI job insights 僅英文、Premium；另有 job match 將開放 Free+Premium（頁面約 2 年前更新） |
| https://www.linkedin.com/help/linkedin/answer/a417251 | Differences between Recruiter … and Recruiter Lite | official help | 2026-12-06 | Recruiter Lite ≤5 seats、30 InMail/seat、可加購 70、上限 120；中國不提供；現行頁未列價格 |
| https://www.linkedin.com/help/recruiter/answer/a414149 | Best practices for writing effective InMail messages in Recruiter | official help | 2026-12-06（搜尋摘要） | 主旨直接、資訊明確 |
| https://premium.linkedin.com/ | LinkedIn Premium 首頁 | official pricing/marketing | 2026-12-06 | 現行方案名稱：Career、Business、All-in-One、Company Page |
| https://premium.linkedin.com/careers/career | Premium Career | official pricing | 2026-12-06 | Career 功能清單；USD $39.99/月、$239.88/年 及其他幣別；Duo |
| https://premium.linkedin.com/careers/compare-plans | Career Plans and Pricing | official pricing | 2026-12-06 | Free vs Career 功能列（含 Knowledge share、AI coaching） |
| https://premium.linkedin.com/small-business/business | Premium Business（last updated 2026-04-20） | official pricing | 2026-12-06 | Business 功能；USD $69.99/月、$539.88/年；365 vs 90 天矛盾 |
| http://premium.linkedin.com/small-business/all-in-one | Premium All-in-One（last updated 2026-04-20） | official pricing | 2026-12-06 | All-in-One 功能、credits；USD $89.99/月、$899.88/年；limited rollout |
| https://premium.linkedin.com/small-business/compare-plans | Small Business Plans and Pricing | official pricing | 2026-12-06 | Business / All-in-One / Company Page 比較；InMail 15/30 rollover 3 個月；availability varies by country |
| https://business.linkedin.com/sales-solutions/compare-plans | Sales Navigator compare plans | official pricing | 2026-12-06 | SN Core $119.99/月、$1,079.88/年；Advanced $159.99/月、$1,799.88/年；Advanced Plus 客製 |
| https://business.linkedin.com/sales-solutions/resources/improve-inmail-response-rates/grab-them-with-a-subject-line | Improve InMail response rates – subject line | official blog/resource | 2026-12-06（搜尋摘要） | 主旨 ≤3 字回覆率 +14%（舊資料） |
| https://www.linkedin.com/business/sales/blog/inmail/inmail-subject-line-tips-for-a-higher-response-rate | InMail Subject Line Tips | official blog | 2026-12-06（搜尋摘要） | 主旨加入姓名/城市/產業/興趣 |
| https://business.linkedin.com/talent-solutions/c/n/inmoments/4-quick-ways-to-improve-your-inmail-response-rates | 4 Quick Ways to Improve Your InMail Response Rates | official blog | 2026-12-06（搜尋摘要） | 主旨 4–5 字（與上條不一致） |
| https://www.linkedin.com/business/talent/blog/product-tips/get-more-inmail-responses | 3 Things You Can Do to Get More InMail Responses | official blog | 2026-12-06（搜尋摘要） | 個人化比群發回覆率 +15% |
| https://news.linkedin.com/2025/LinkedIn-Introduces-New-AI-Powered-People-Search-Experience-to-Premium-Subscribers-in-the-US | AI-Powered People Search for Premium (US) | official news | 2026-12-06（搜尋摘要） | 2025 AI 人員搜尋限美國 Premium |
| https://www.fastcompany.com/91467930/linkedin-ai-powered-job-search | LinkedIn AI-powered job search | blog/press | 2026-12-06（搜尋摘要） | AI 職缺搜尋適用範圍（與其他來源衝突） |
| https://www.linkedin.com/pulse/linkedin-limits-2025-complete-breakdown-hasamud-din-ossnf | LinkedIn Limits in 2025 | community | 2026-12-06（搜尋摘要） | 每週約 100 邀請之說（UNVERIFIED） |
| https://github.com/gitroomhq/postiz-app/issues/1680 | Postiz issue（member post analytics） | community | 2026-12-06（搜尋摘要） | 第三方工具整合 `r_member_postAnalytics` 的佐證（僅參考） |
| https://help.meetup.com/hc/en-us/articles/41453576628749 | Meetup API access（Pro） | official help（Meetup） | 2026-12-06（搜尋摘要） | Meetup API 需 Pro 訂閱且需核准 |
| https://www.mongodb.com/events/mongodb-local | MongoDB.local | official event page | 2026-12-06（搜尋摘要） | MongoDB.local 巡迴活動入口 |
| https://www.vktr.com/events/conference/databricks-data-ai-summit-san-francisco-2027/ | Data + AI Summit 2027 listing | community/aggregator | 2026-12-06（搜尋摘要） | 2027-06-21–24 SF（UNVERIFIED，需官方確認） |
| https://dev.events/mongo | MongoDB conferences 2026/2027 | community/aggregator | 2026-12-06（搜尋摘要） | MongoDB 相關活動清單 |
| https://itsourcecode.com/linkedin/linkedin-career-vs-business/ 等第三方價格文章 | Premium 價格比較（第三方） | blog | 2026-12-06（搜尋摘要） | 記錄與官方價格衝突（$29.99 vs $39.99 等）；不採用 |

「僅搜尋摘要」表示只讀到搜尋引擎回傳的摘要，未完整讀取頁面；相關結論已在各文件中降級為 PARTIALLY VERIFIED 或 UNVERIFIED。
