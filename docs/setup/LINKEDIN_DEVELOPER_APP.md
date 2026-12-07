# LinkedIn Developer App 設定（O-07，選配）

> 只有要用「一鍵 API 發文」才需要。不設定也能用：核准 → 複製文字 → LinkedIn 發文或原生排程 → 回系統標記已發布。
> 事實來源與 UNVERIFIED 項目：[`../research/LINKEDIN_PREMIUM_AND_SETUP.md`](../research/LINKEDIN_PREMIUM_AND_SETUP.md)（2026-12-07）。

## 只有你本人能做的步驟（約 15 分鐘）

1. 開 <https://www.linkedin.com/developers/apps> → **Create app**。
   - App name：任意（例：`Personal Career Copilot`）。
   - **LinkedIn Page**：必須關聯一個公司頁。建議建立你自己的小型頁面（不要用雇主的頁面；若選了別人管理的頁面，需該頁 super admin 在 30 天內核准）。系統不會替你建立任何公開頁面。
2. App → **Products**：加入 **Sign In with LinkedIn using OpenID Connect** 與 **Share on LinkedIn**。
3. App → **Auth** → Authorized redirect URLs 加入（必須完全一致）：
   `http://127.0.0.1:8000/auth/linkedin/callback`
   - 若 LinkedIn 不接受 `http://127.0.0.1`（T-02，UNVERIFIED），改用官方 token generator 取得 token，或維持手動發文。
4. 複製 **Client ID** 與 **Client Secret** → 本系統「設定 → API key 與 app 憑證」貼上（存 Windows Credential Manager；**不要貼到對話或 git**）。
5. 「設定 → LinkedIn」→ **Connect** → 在 linkedin.com 登入並同意 `openid profile email w_member_social`。

## 系統端已完成

- OAuth：state 單次使用、10 分鐘過期；token Fernet 加密存放；60 天到期前 7 天在儀表板提醒（此層級沒有 refresh token，需重新授權）。
- Posts API（`/rest/posts`，`LinkedIn-Version` + `X-Restli-Protocol-Version: 2.0.0`）；圖片：`initializeUpload` → PUT → `content.media.id`。
- 發布需：已核准（文字 hash + 圖片 sha256）+ 重新輸入 6 碼確認碼 + `publish_mode=click`；走 outbox（冪等、逾時進入人工對帳）。
- **不做**自動/定時 API 發文（API Terms §3.1(26)「automate posting」）。排程請用 LinkedIn 原生排程。
- `/integrations` 顯示 client id 是否已設定、redirect URI 是否正確。
