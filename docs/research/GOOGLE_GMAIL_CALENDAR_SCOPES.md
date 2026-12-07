# Google Gmail / Calendar 最小 OAuth Scopes 研究

> 存取日期：2026-12-07｜範圍：單人、本機 FastAPI（Windows）個人職涯助理；**絕不自動寄信**
> 標記說明：**UNVERIFIED** = 未能在官方來源確認；**解讀** = 依官方文字所做的推論。
> 本文件為 AI 輔助研究草稿，使用前需人工審閱。

## 1. 結論摘要（TL;DR）

| 需求 | 建議 scope | 備註 |
|---|---|---|
| (a) 讀 recruiter email 判斷應徵狀態 | **首選 `gmail.metadata`**（只看 From/Subject/Date/labels）；需要內文時才用 `gmail.readonly` | 兩者**都是 Restricted scope**；`gmail.metadata` 不能用 `q` 搜尋。 |
| (b) 建立面試行事曆事件 | **`calendar.app.created`**（App 自建的專用日曆）；要寫入主日曆才用 `calendar.events.owned` | 不加 attendees、`sendUpdates=none` → 不會寄出任何邀請信。 |
| 絕不自動寄信 | **不要申請** `gmail.send`、`gmail.compose`、`gmail.modify`、`https://mail.google.com/` | readonly/metadata 在權限上就無法寄信。 |
| 驗證 | 個人自用屬 "verification not needed"；建議 **Personal mode** 或 External + 自己為唯一使用者 | Testing 狀態 refresh token **7 天**到期；CASA 僅在 restricted 資料經「伺服器」儲存/傳輸時需要。 |
| OAuth flow | Desktop app client + loopback `http://127.0.0.1:<random port>` + **PKCE (S256)** | OOB copy/paste 已停用。 |

## 2. Gmail：讀取 recruiter email

### 2.1 Scope 分級（官方）

來源：<https://developers.google.com/workspace/gmail/api/auth/scopes>

| Scope | 官方說明 | 分級 |
|---|---|---|
| `gmail.labels` | View and edit email labels | Non-sensitive |
| `gmail.send` | Send email on the user's behalf | Sensitive |
| `gmail.metadata` | "View your email message metadata such as labels and headers, but not the email body." | **Restricted** |
| `gmail.readonly` | View email messages and settings | **Restricted** |
| `gmail.compose` / `gmail.modify` / `gmail.insert` | 草稿/寄信/修改 | Restricted |
| `https://mail.google.com/` | 完整存取含永久刪除 | Restricted |

### 2.2 `gmail.metadata` vs `gmail.readonly`

| 面向 | `gmail.metadata` | `gmail.readonly` |
|---|---|---|
| 讀 headers（From、Subject、Date） | 可 | 可 |
| 讀內文 body | **不可** | 可 |
| `users.messages.list` 的 `q` 搜尋 | **不可**："Parameter cannot be used when accessing the api using the gmail.metadata scope."（<https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/list>） | 可（如 `q="newer_than:30d (interview OR 面試)"`） |
| 能否取得 `snippet` | **UNVERIFIED** | 可 |
| 驗證負擔 | Restricted | Restricted（相同） |
| 資料最小化 | 較佳 | 較差 |

**實務影響：**

- 用 `gmail.metadata` 時，無法用 Gmail 搜尋語法篩選，只能用 `labelIds`（如 `INBOX`、`CATEGORY_UPDATES`）分頁列出，再 `messages.get(format=metadata, metadataHeaders=[From, Subject, Date])` 在本機以規則/本機 LLM 分類。
- 若只靠 Subject + 寄件網域判斷「感謝應徵 / 面試邀約 / 拒絕信」不夠準，才升級為 `gmail.readonly`。
- 另一折衷：使用者在 Gmail 自建 filter，把 recruiter 信件貼上 label（如 `Job/Recruiter`）→ App 以 metadata scope 只列這個 label。
- 因兩者都是 Restricted，**驗證成本相同**；選 metadata 的理由純粹是資料最小化。

### 2.3 Restricted scope 的驗證與 CASA

來源：<https://developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification>、<https://support.google.com/cloud/answer/13464323?hl=en>

- 公開給一般使用者的 App 使用 Restricted scope → 需 restricted scope verification，可能包含 **security assessment（CASA，由 App Defense Alliance 框架、Google 核可的評估機構執行）**，且 "at least every 12 months" 重新評估。
- CASA 觸發條件："If you store or transmit restricted scope data on servers, then you need to complete a security assessment." → **解讀**：純本機處理、不經第三方伺服器的 App 不在此觸發條件內，但官方未明列「本機 App」例外：**UNVERIFIED**。
- **不需要驗證的情況**（官方 "When is verification not needed"）：
  1. **Personal use / Personal mode**："If you are the only user of your app, you can create your project and OAuth client in Personal mode"；"Personal mode apps are restricted exclusively to the creator's Google Account."；且 "a project cannot be shared with other users or converted to an External or Internal app."
  2. Limited audience（< 100 users）：可繼續使用，但需點過 unverified app 警告畫面。
  3. Internal（Workspace/Cloud Identity 組織內）。
  4. Development/testing/staging。
- 即使免驗證，仍須遵守 Google API Services User Data Policy。

### 2.4 Publishing status 限制

來源：<https://support.google.com/cloud/answer/15549945>、<https://developers.google.com/identity/protocols/oauth2>

**Testing：**

- 最多 **100 test users**（加入即消耗 quota）。
- 使用者會看到警告畫面；"Authorizations by a test user will expire seven days from the time of consent."
- 官方 OAuth 文件："issued a refresh token expiring in 7 days"（External user type + Testing），**例外**：只要求 name/email/profile 時不受限。→ Gmail/Calendar scopes 會受 7 天限制，**每週要重新授權**。

**In production（未驗證）：**

- 申請未核准的 sensitive/restricted scope 時顯示 "Unverified apps" 警告。
- User cap："100 new users in total"（整個 project 生命週期，不可重置）。
- 7 天 refresh token 限制**只針對 Testing**；production 狀態不受此限（**解讀**，依官方條文反推）。

**其他 refresh token 失效條件（官方）：** 使用者撤銷、6 個月未使用、**使用者改密碼且 token 含 Gmail scopes**、每個 client ID 每帳號上限 100 個 refresh token（超過時最舊者自動失效）、admin 限制、time-based access 到期。

**Personal mode 下 refresh token 是否有 7 天限制：UNVERIFIED**（官方頁面未說明）。

### 2.5 單人本機 App 的建議配置

1. 優先嘗試 **Personal mode** 建立 project + OAuth client（僅自己帳號可用、免驗證）。若 refresh token 仍 7 天到期或 Personal mode 不支援 restricted scopes（**UNVERIFIED**），改用：
2. **External + In production（不送驗證）**，只有自己授權 → 會看到 unverified 警告（點「進階 → 前往」），user cap 100 對單人無影響，避免 Testing 的 7 天到期。
3. 不要用公司 Workspace 帳號建立 project 或授權（個人求職資料不應進入公司租戶；Internal 類型也會綁公司組織）。
4. Token 存放：refresh token 存 Windows Credential Manager（`keyring` 套件）或加密檔，**不可 commit**；`client_secret.json` 放 `.gitignore` 目錄。
5. Email 內容屬第三方個資（recruiter 姓名、email）→ 依隱私規則**只在本機處理（規則或 Ollama）**，不送外部 LLM；資料庫只存分類結果與 message ID，不存全文。

## 3. Google Calendar：建立面試事件

### 3.1 Scope 比較

來源：<https://developers.google.com/workspace/calendar/api/auth>、<https://developers.google.com/workspace/calendar/api/v3/reference/events/insert>

| Scope | 官方說明 | events.insert 可用 | 評估 |
|---|---|---|---|
| `calendar.app.created` | "Make secondary Google calendars, and see, create, change, and delete events on them." | 是 | **最小權限**：App 只能碰自己建立的日曆（例如「面試」日曆），看不到主日曆。 |
| `calendar.events.owned` | "See, create, change, and delete events on Google calendars you own." | 是 | 可寫入主日曆；範圍比 app.created 大但不含他人日曆。 |
| `calendar.events` | "View and edit events on all your calendars." | 是 | 過寬。 |
| `calendar` | 完整存取含分享、永久刪除 | 是 | 過寬，不要用。 |
| `calendar.events.freebusy` | 查看可用時段 | 否 | 若要檢查衝突可加（選配）。 |

- 各 Calendar scope 的 sensitive/non-sensitive 分級：官方 Calendar 頁未標示，**UNVERIFIED**（一般認知 Calendar 讀寫 scope 屬 Sensitive，非 Restricted → 不需 CASA）。
- 建議：**`calendar.app.created`**；App 首次執行時 `calendars.insert` 建立「Interviews」日曆並記錄其 calendarId。使用者可在 Google Calendar 中同時看到此日曆。需要看主日曆衝突時再加 `calendar.events.freebusy`。

### 3.2 避免寄出任何邀請信

- `events.insert` 的 `sendUpdates` 預設為 **`externalOnly`**（會通知非 Google Calendar 的賓客）；選項 `all` / `externalOnly` / `none`。
- 本專案規則：**不加入 attendees**，且一律明確傳 `sendUpdates=none`。官方雖警告 `none` "can have significant adverse effects"（指賓客不知道事件變更），但在不加 attendees 的情境下即無影響。
- 面試官資訊（姓名/email）只寫在本機資料庫，不寫入事件 description（避免第三方個資同步到雲端日曆）——可依個人偏好調整。

## 4. Desktop / Installed app OAuth flow（loopback + PKCE）

來源：<https://developers.google.com/identity/protocols/oauth2/native-app>

- OAuth client 類型：**Desktop app**。
- Redirect：`http://127.0.0.1:<port>` 或 `http://[::1]:<port>`；`localhost` 可用但 "this configuration may cause issues with client firewalls."
- Port：App 啟動時 "start an HTTP listener on a random available port"，將該 port 帶入 `redirect_uri`（Desktop client 允許任意 port）。
- **PKCE**："Always use PKCE"；`code_challenge_method=S256`。
- Desktop app 是 public client，`client_secret` 視為**非機密**，token 交換可選擇帶或不帶。
- OOB（手動 copy/paste code）與 custom URI scheme：**已不支援**。
- Incremental authorization："not supported for installed apps or devices" → 一次申請所需的全部 scopes（例如 `gmail.metadata` + `calendar.app.created`）。
- 實作：`google-auth-oauthlib` 的 `InstalledAppFlow.from_client_secrets_file(...).run_local_server(port=0)` 即為 loopback + 隨機 port（PKCE 預設是否開啟：**UNVERIFIED**，實作時確認或手動帶 `code_verifier`）。
- 與 FastAPI 整合：可直接由 FastAPI 提供 `/oauth/google/callback`，但 Desktop client 的 redirect 需為 loopback；本機 FastAPI 本身就在 `127.0.0.1`，固定 port 亦可。

## 5. 最終建議（單人本機 App、絕不自動寄信）

1. Scopes（一次申請）：
   - `https://www.googleapis.com/auth/gmail.metadata`（不足時改 `gmail.readonly`，二擇一，不要同時申請）
   - `https://www.googleapis.com/auth/calendar.app.created`
   - 選配：`calendar.events.freebusy`
2. 明確**不申請**：`gmail.send`、`gmail.compose`、`gmail.modify`、`gmail.insert`、`https://mail.google.com/`、`calendar`、`calendar.events`。
3. 在程式啟動時檢查 token 實際授予的 scopes；若出現任何寄信類 scope 則拒絕運作（防呆）。
4. Project 設定：Personal mode（首選）或 External + In production 未驗證、只有自己授權；避免 Testing 的 7 天到期。
5. 隱私：email 分類只在本機（規則 + Ollama）；不送外部 LLM；資料庫不存信件全文；行事曆不加 attendees、`sendUpdates=none`。

## 6. 參考來源（存取日期 2026-12-07）

- Gmail API scopes：<https://developers.google.com/workspace/gmail/api/auth/scopes>
- users.messages.list（q 與 metadata）：<https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/list>
- Calendar API scopes：<https://developers.google.com/workspace/calendar/api/auth>
- events.insert（scopes、sendUpdates）：<https://developers.google.com/workspace/calendar/api/v3/reference/events/insert>
- Using OAuth 2.0（refresh token 失效條件、7 天規則）：<https://developers.google.com/identity/protocols/oauth2>
- OAuth for installed apps（loopback、PKCE）：<https://developers.google.com/identity/protocols/oauth2/native-app>
- Manage App Audience（Testing / In production）：<https://support.google.com/cloud/answer/15549945>
- When is verification not needed（Personal mode）：<https://support.google.com/cloud/answer/13464323?hl=en>
- Restricted scope verification（CASA）：<https://developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification>
- Restricted scopes 清單：<https://support.google.com/cloud/answer/13464325>
