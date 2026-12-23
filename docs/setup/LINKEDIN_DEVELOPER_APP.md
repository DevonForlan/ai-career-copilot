# LinkedIn Developer App Setup (O-07, Optional)

> Required only for one-click API publishing. Without setup, you can still approve → copy text → publish or use native LinkedIn scheduling → mark as published in the system.
> Sources and UNVERIFIED items: [`../research/LINKEDIN_PREMIUM_AND_SETUP.md`](../research/LINKEDIN_PREMIUM_AND_SETUP.md) (2026-12-07).

## Steps Only You Can Perform (Approximately 15 Minutes)

1. Open <https://www.linkedin.com/developers/apps> → **Create app**.
   - App name: any name (e.g., `Personal Career Copilot`).
   - **LinkedIn Page:** A company page is required. Create your own small page rather than using your employer's page. If another person manages the selected page, its super admin must approve within 30 days. The system will not create any public page for you.
2. App → **Products**: Add **Sign In with LinkedIn using OpenID Connect** and **Share on LinkedIn**.
3. App → **Auth** → add Authorized redirect URLs (must match exactly):
   `http://127.0.0.1:8000/auth/linkedin/callback`
   - If LinkedIn does not accept `http://127.0.0.1` (T-02, UNVERIFIED), use the official token generator or continue manual posting.
4. Copy **Client ID** and **Client Secret** into the system's Settings → API keys and app credentials (stored in Windows Credential Manager; **do not paste into chat or git**).
5. Settings → LinkedIn → **Connect** → sign in at linkedin.com and consent to `openid profile email w_member_social`.

## Implemented on the System Side

- OAuth: single-use state, 10-minute expiry; token storage encrypted with Fernet; dashboard reminder seven days before the 60-day expiry (this tier has no refresh token, so reauthorization is required).
- Posts API (`/rest/posts`, `LinkedIn-Version` + `X-Restli-Protocol-Version: 2.0.0`); image: `initializeUpload` → PUT → `content.media.id`.
- Publishing requires approval (text hash + image sha256), re-entry of a six-digit confirmation code, and `publish_mode=click`; uses the outbox (idempotency, manual reconciliation on timeout).
- **No** automatic/scheduled API publishing (API Terms §3.1(26), "automate posting"). Use native LinkedIn scheduling.
- `/integrations` shows whether the client ID is configured and the redirect URI is correct.
