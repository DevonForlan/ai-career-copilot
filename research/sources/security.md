# Sources — Security & Compliance Research

Companion to [`docs/research/SECURITY_COMPLIANCE_RESEARCH.md`](../../docs/research/SECURITY_COMPLIANCE_RESEARCH.md). Type: `official` (first-party terms/docs/law), `official-code` (first-party repo/package page), `secondary` (law firm / news / blog), `community` (issue tracker). "Fetched" = page content read directly on the access date; "search" = confirmed only via search-result summaries.

| URL | Type | Accessed | Supports |
|---|---|---|---|
| https://www.linkedin.com/legal/user-agreement | official (fetched) | 2026-12-06 | §8.2 Don'ts items 2/4/13 (scraping, bots, browser plugins, copying); §3.6 Gen AI; effective 2025-11-03 |
| https://www.linkedin.com/legal/professional-community-policies | official (fetched) | 2026-12-06 | Authenticity, misleading info, synthetic media disclosure, artificial engagement |
| https://www.linkedin.com/legal/l/api-terms-of-use | official (fetched) | 2026-12-06 | Storage only as necessary, deletion, no combining/commingling, no automate posting, no scheduled profile refresh; revised 2022-12-13 |
| https://learn.microsoft.com/en-us/linkedin/consumer/integrations/self-serve/share-on-linkedin | official (fetched) | 2026-12-06 | `w_member_social` self-serve, ugcPosts, `X-RestLi-Id`, member 150/day, app 100k/day |
| https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api | official (fetched) | 2026-12-06 | Posts API replaces ugcPosts; `x-restli-id`; no idempotency key; author finder needs restricted `r_member_social`; delete idempotent; 202601 sunset 2027-01-15 |
| https://learn.microsoft.com/en-us/linkedin/shared/api-guide/concepts/rate-limits | official (fetched) | 2026-12-06 | Daily limits reset at UTC midnight; 429; no Retry-After mentioned |
| https://www.linkedin.com/help/linkedin/answer/a6282984 | official (search) | 2026-12-06 | C2PA icon on signed images/videos |
| https://news.linkedin.com/2024/May/linkedin-rolls-out-c2pa-ai-generated-content-standard | official (search) | 2026-12-06 | LinkedIn adopts C2PA labeling (2024-05) |
| https://newmedialaw.proskauer.com/2022/12/08/hiq-and-linkedin-reach-proposed-settlement-in-landmark-scraping-case/ | secondary (search) | 2026-12-06 | hiQ consent judgment, $500k, permanent injunction, breach of contract SJ |
| https://www.zwillgen.com/alternative-data/hiq-v-linkedin-wrapped-up-web-scraping-lessons-learned/ | secondary (search) | 2026-12-06 | hiQ outcome; CFAA vs contract distinction |
| https://natlawreview.com/article/linkedin-s-data-scraping-battle-hiq-labs-ends-proposed-judgment | secondary (search) | 2026-12-06 | hiQ stipulated judgment terms |
| https://docs.greenhouse.io/job-board.html | official (fetched) | 2026-12-06 | GET endpoints unauthenticated; only application POST needs Basic Auth; may be rate limited |
| https://github.com/lever/postings-api | official-code (fetched) | 2026-12-06 | Published postings public; apply limit 2/s; no GET limit stated |
| https://developers.ashbyhq.com/docs/public-job-posting-api | official (fetched) | 2026-12-06 | Public job board endpoint format; no auth/limits stated |
| https://github.com/HackerNews/API | official-code (fetched) | 2026-12-06 | "There is currently no rate limit." |
| https://redditinc.com/policies/data-api-terms | official (fetch FAILED) | 2026-12-06 | Not read — Reddit claims UNVERIFIED |
| https://data365.co/blog/reddit-api-limits | secondary (search) | 2026-12-06 | Reddit 100 QPM OAuth, ML training restriction (unverified) |
| https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=I0050021 | official law (fetched) | 2026-12-06 | 個資法 §2, §19, §20, §51; amended 2025-11-11 (effective date TBD by Executive Yuan) |
| https://www.leeandli.com/TW/NewslettersDetail/7532.htm | secondary (search) | 2026-12-06 | 2025 PDPA amendment context (PDPC, breach notification) |
| https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=J0070017 | official law (fetched) | 2026-12-06 | 著作權法 §52 quotation, §64 attribution, §65 fair-use factors; amended 2022-06-15 |
| https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng | official law (fetched, truncated) | 2026-12-06 | GDPR Recital 18 household exemption (Art. 2(2)(c) not reached in fetch) |
| https://aistudio.google.com/docs/terms (redirect from ai.google.dev/gemini-api/terms) | official (fetched) | 2026-12-06 | Unpaid Services used to improve products, human review, "do not submit sensitive…"; Paid not used; EEA/UK/CH rule; effective 2026-03-23 |
| https://aistudio.google.com/docs/available-regions | official (fetched) | 2026-12-06 | Taiwan is an available region |
| https://developers.google.com/terms/api-services-user-data-policy | official (fetched) | 2026-12-06 | Limited Use requirements; restricted scope security assessment |
| https://developers.google.com/identity/protocols/oauth2 | official (fetched) | 2026-12-06 | Testing status → 7-day refresh token; 100 refresh tokens per account per client |
| https://support.google.com/cloud/answer/15549945 | official (fetched) | 2026-12-06 | Testing: 100 test users, 7-day expiry; Personal mode: single account, no verification, no 7-day expiry, irreversible |
| https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data | official (fetched) | 2026-12-06 | Anthropic API 30-day deletion, exceptions (2y T&S, 5y feedback, Files API, ZDR agreement) |
| https://privacy.claude.com/en/articles/7996868-is-my-data-used-for-model-training | official (fetched) | 2026-12-06 | Commercial/API inputs not used for training by default |
| https://developers.openai.com/api/docs/guides/your-data (redirect from platform.openai.com) | official (fetched) | 2026-12-06 | No training by default; 30-day abuse logs; Responses `store`; ZDR needs approval |
| https://docs.ollama.com/faq | official (fetched) | 2026-12-06 | Local = no prompt visibility; cloud models process data; `OLLAMA_NO_CLOUD=1` |
| https://learn.microsoft.com/en-us/windows/win32/api/wincred/ns-wincred-credentiala | official (fetched) | 2026-12-06 | CRED_MAX_CREDENTIAL_BLOB_SIZE = 5*512 = 2560 bytes; name/comment limits; persist modes |
| https://github.com/jaraco/keyring/issues/540 | community (fetched) | 2026-12-06 | ~1280-char practical limit (UTF-16); still open; sharding/external-encryption workarounds |
| https://sources.debian.org/src/python-keyring/25.7.0-1/keyring/backends/Windows.py | official-code mirror (search) | 2026-12-06 | WinVaultKeyring uses win32cred.CredWrite with CredentialBlob=password |
| https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata | official (fetched) | 2026-12-06 | DPAPI user/machine scope, LOCAL_MACHINE flag, entropy, MAC; PromptStruct removal April 2027 |
| https://pypi.org/project/sqlcipher3-wheels/ | official-code (fetched) | 2026-12-06 | 0.5.7 (2026-01-07), win_amd64 wheels cp38–cp314; SQLCipher 4 build note |
| https://docs.github.com/en/code-security/secret-scanning/introduction/about-secret-scanning | official (fetched) | 2026-12-06 | Secret scanning availability: public free; org private needs Secret Protection; user-owned only GHEC EMU |
| https://docs.github.com/en/code-security/how-tos/secure-your-secrets/prevent-future-leaks/push-protection-for-users | official (search) | 2026-12-06 | Push protection for users on by default for public repos only |
| https://docs.github.com/en/code-security/dependabot/dependabot-alerts/about-dependabot-alerts | official (fetched) | 2026-12-06 | Does not state personal private repo pricing (Dependabot claim UNVERIFIED) |
| https://github.com/gitleaks/gitleaks | official-code (fetched) | 2026-12-06 | pre-commit hook id `gitleaks`; MIT; feature complete, security patches only, Betterleaks |
| https://github.com/Yelp/detect-secrets | official-code (fetched) | 2026-12-06 | Baseline, pre-commit, entropy/keyword/regex, AWSKeyDetector, JwtTokenDetector; not sure-fire |
| https://pypi.org/project/pip-audit/ | official-code (fetched) | 2026-12-06 | 2.10.1 (2026-06-10); PyPI/OSV; `-r requirements.txt` |
| https://presidio.dataprivacystack.org/ (redirect from microsoft.github.io/presidio) | official (fetched) | 2026-12-06 | Analyzer/anonymizer, custom & deny-list recognizers, "no guarantee…", community-owned transition |
| https://genai.owasp.org/llm-top-10/ | official (fetched) | 2026-12-06 | OWASP Top 10 for LLM Apps 2025 list |
| https://genai.owasp.org/llmrisk/llm01-prompt-injection/ | official (fetched) | 2026-12-06 | LLM01 mitigations; indirect prompt injection definition |
| https://genai.owasp.org/llmrisk/llm062025-excessive-agency/ | official (fetched) | 2026-12-06 | LLM06 root causes and mitigations incl. HITL, complete mediation |
| https://docs.python.org/3/library/sqlite3.html | official (fetched) | 2026-12-06 | `Connection.backup()` online backup, added 3.7 |
| https://www.sqlite.org/lang_vacuum.html | official (fetched) | 2026-12-06 | `VACUUM INTO` consistent snapshot; interruption caveat; vs backup API |
| https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/ | official (not fetched) | 2026-12-06 | Full jitter backoff formula (PARTIALLY VERIFIED, from prior knowledge) |
| https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter | official (redirect seen, not read) | 2026-12-06 | Timeouts/retries/jitter guidance (PARTIALLY VERIFIED) |
| https://www.rfc-editor.org/rfc/rfc9110#name-retry-after | official standard (not fetched) | 2026-12-06 | Retry-After semantics |
