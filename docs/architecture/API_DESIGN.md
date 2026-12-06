# API Design

兩類介面：(1) 本機 HTTP（FastAPI，只綁 `127.0.0.1`，供 HTMX UI 使用）；(2) CLI（供 Task Scheduler）。另列出對外部 API 的呼叫規格。

## 1. 本機 HTTP API（Phase 1 起）

慣例：
- 只監聽 `127.0.0.1:8000`；不開放區網。
- HTML 優先（HTMX partial），同一路由加 `Accept: application/json` 回 JSON（方便測試與日後擴充）。
- 會改變狀態的請求一律 `POST`，帶 CSRF token（同源 cookie + hidden field）。
- 「人工核准」類端點要求在 UI 上明確點擊；不提供批次核准端點。

| Method | Path | 說明 |
|---|---|---|
| GET | `/` | Overview Dashboard |
| GET/POST | `/kb`, `/kb/{id}` | 知識庫列表/編輯（含 verification、confidentiality、allowed_* 旗標） |
| POST | `/kb/import/linkedin-export` | 匯入官方 LinkedIn 資料匯出 zip（本機處理） |
| GET | `/jobs?min_score=&country=&visa=` | 職缺列表（含分數、hard fail 原因） |
| GET | `/jobs/{id}` | 職缺詳情 + 匹配報告（每維度證據） |
| POST | `/jobs/{id}/status` | 加入 shortlist / 忽略 |
| POST | `/jobs/fetch` | 立即抓取（與排程同邏輯） |
| GET/POST | `/posts`, `/posts/{id}` | 文章列表/編輯 |
| POST | `/posts/{id}/brief` | 產生 research brief |
| POST | `/posts/{id}/draft` | 產生草稿 |
| POST | `/posts/{id}/review` | 執行 review（fact/confidential/originality） |
| POST | `/posts/{id}/approve` | **人工核准**（記錄 hash） |
| POST | `/posts/{id}/publish` | 立即發布（建立 outbox 並處理） |
| POST | `/posts/{id}/schedule` | 設定排程（click 模式只提醒） |
| POST | `/outbox/{id}/reconcile` | 人工對帳：`was_published=true/false` |
| POST | `/posts/{id}/metrics` | 手動輸入成效 |
| GET/POST | `/applications`, `/applications/{id}` | 求職追蹤 |
| POST | `/applications/{id}/package` | 產生 tailored resume + cover letter 草稿 |
| GET | `/auth/linkedin/start` → `/auth/linkedin/callback` | OIDC 授權（驗證 state） |
| GET/POST | `/settings` | 偏好、provider 選擇、訂閱方案、發布模式 |

## 2. CLI（`python -m copilot.cli`）

```
copilot db init|backup|restore <file>
copilot jobs fetch [--company X] [--all]
copilot jobs score [--new|--all]
copilot topics scan
copilot publish due            # click 模式：只發通知；schedule 模式：處理到期 outbox
copilot auth check             # token 到期提醒
copilot kb export --format json-resume
```
所有指令：冪等、非零結束碼代表失敗、log 寫入 `logs/YYYY-MM-DD.log`。

## 3. 外部 API 呼叫規格（已驗證的部分）

### LinkedIn（自助產品）
| 動作 | 請求 | 備註 |
|---|---|---|
| 授權 | `GET https://www.linkedin.com/oauth/v2/authorization?response_type=code&client_id&redirect_uri&state&scope=openid profile w_member_social` | state 防 CSRF |
| 換 token | `POST https://www.linkedin.com/oauth/v2/accessToken`（form） | 60 天，無 refresh token |
| 取得 member id | `GET https://api.linkedin.com/v2/userinfo` → `sub` | author = `urn:li:person:{sub}`（首次真實呼叫需確認） |
| 發文 | `POST https://api.linkedin.com/rest/posts`，headers `Linkedin-Version: YYYYMM`、`X-Restli-Protocol-Version: 2.0.0` | 201 + `x-restli-id`；`commentary` 需跳脫保留字元 |
| 圖片 | `POST /rest/images?action=initializeUpload` → `PUT uploadUrl` → `content.media.id` | 無法讀回處理狀態 |
| 文件 | `POST /rest/documents?action=initializeUpload` | PDF/PPT/DOC ≤100MB、≤300 頁 |
| 限制 | 150 次/會員/日、100,000 次/App/日（UTC 午夜重置） | |

### 公開職缺 API（免金鑰，live PoC 已驗證）
| ATS | Endpoint |
|---|---|
| Greenhouse | `GET https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true` |
| Lever | `GET https://api.lever.co/v0/postings/{company}?mode=json` |
| Ashby | `GET https://api.ashbyhq.com/posting-api/job-board/{name}?includeCompensation=true` |

User-Agent 使用通用名稱（`personal-job-research/0.1`），不含個人資訊；每個 board 每日最多 1 次。

### LLM
透過官方 SDK；Anthropic 使用 `messages.create` + `output_config.format`（JSON schema 結構化輸出），檢查 `stop_reason == "refusal"`。

## 4. 錯誤處理約定

| 類別 | 行為 |
|---|---|
| 外部 429 / 5xx | backoff + jitter，遵守 Retry-After，最多 5 次 |
| 外部 4xx（非 429） | 永久失敗，顯示錯誤內容給使用者 |
| 逾時（對外寫入） | `needs_reconcile`，人工確認 |
| 逾時（讀取） | 重試 3 次後記錄失敗，不影響其他來源 |
| `EgressBlocked` | 在 UI 顯示偵測到的類型，讓使用者改寫素材 |
| LLM 拒答 / JSON 解析失敗 | 標記該步驟 `failed`，保留輸入以便重跑 |
