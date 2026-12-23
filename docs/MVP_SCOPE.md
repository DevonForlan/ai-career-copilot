# MVP Scope

## 1. MVP in One Sentence

**Automatically find worthwhile overseas openings every day and explain why they fit; produce one sourced and checked English technical article each week, publishing only after my approval; and quickly generate tailored resumes containing only authentic experience.**

## 2. Why These Three Functions

| Choice | Rationale |
|---|---|
| Job discovery + explainable matching | Highest value and feasibility: public ATS APIs need no key or authorization, and a live PoC succeeded on 936 real openings across four companies |
| Content Studio (including checks) + approval-based publication | Core personal-brand workflow; LinkedIn self-service API supports text/image/document posts; verification differentiates it from other tools |
| Resume tailoring (DOCX) | Shares skill vocabulary and KB with job matching, low marginal cost; PoC complete |

Deferred: Gmail/Calendar automation (requires Google OAuth configuration), Premium manual forms, networking, interviews, learning, AI cover images, cloud deployment.

## 3. In Scope (MVP = P0 of Phases 1–5)

1. **Foundation:** SQLite schema, FastAPI + HTMX skeleton, Settings, EgressGate, keyring secret management, daily backups, CLI + Task Scheduler installer.
2. **Knowledge base:** KB CRUD (including confidentiality / allowed_* / verification), official LinkedIn export import (Profile, Positions, Skills, Education, Certifications), denylist management.
3. **Jobs:** Greenhouse/Lever/Ashby retrieval (user-maintained company list), deduplication, rule parsing, four-state visa status, rubric-v1 scoring and reporting, job list/detail pages, shortlist.
4. **Content:** Manual topic selection, manual/RSS sources, brief (quotation verification), draft (one LLM provider + mock), review checks, programmatic technical diagrams, approval.
5. **Publishing:** LinkedIn OIDC, text + single-image post, outbox (idempotency/backoff/reconciliation), **click mode** publishing, scheduling reminders, token-expiry reminders.
6. **Resumes:** Tailored DOCX and authenticity report based on a JD; application tracker (manual status).

## 4. Out of Scope (Deferred, Architecture Allows for Them)

Automatic scheduled posting (compliance unresolved), article performance API (unavailable), Gmail/Calendar, cover letter generation, PDF (if Phase 5 has no simple reliable solution, use DOCX → user saves PDF in Word), company research, market statistics page, Premium/InMail, networking, interviews, learning, AI images, cloud deployment, bilingual UI.

## 5. MVP Completion Criteria

- Automatically fetch openings from ≥ 30 target companies every day for two consecutive weeks. Dashboard displays new jobs and scores. Verify visa classification and evidence against 20 sampled records with 100% accuracy (never classify NOT_SPECIFIED as AVAILABLE).
- At least two articles complete the full process with actual user-approved publication (**real API posting requires personal user authorization; Phase 0 has not yet started**).
- At least three tailored resumes produced; every bullet in the authenticity report corresponds to a KB record.
- `pytest` and CI (windows-latest) all green; `pip-audit` reports no high-risk issues.
- EgressGate blocks 100% of the confidential test set (including customer names, intranet IPs, and connection strings).

## 6. Estimated MVP Effort (One Developer, Evenings/Weekends)

| Area | Estimate | Basis |
|---|---|---|
| Foundation + KB + import | 1.5 weeks | Schema complete |
| Job UI + scheduling + company list | 1 week | Core logic complete |
| Content Studio UI + LLM provider | 1.5 weeks | brief/review complete |
| Actual LinkedIn integration | 0.5 weeks | User must create Developer App + Company Page |
| Resumes + tracking | 0.5 weeks | tailor/DOCX complete |
| Total | **Approximately 5 weeks** | Estimate, not a commitment |
