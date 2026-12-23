# UI Design

## 1. Technology and Language

- FastAPI + server-rendered Jinja2 + HTMX (partial updates) + one CSS file. No SPA or build pipeline.
- **Interface language: Traditional Chinese**; generated content (LinkedIn articles, resumes, cover letters, interview answers): **English**, with a toggle for the Chinese reference translation.
- Full bilingual UI assessment: extract all template strings into a dictionary (Jinja2 + simple `t()` function), approximately 1–2 days of work. Low value for one user → **out of MVP scope**; centralize template strings to preserve the option (DECISION_LOG D-011).

## 2. Information Architecture (21 Proposed Pages Consolidated into 10 Navigation Items)

| Navigation | Included Pages (Original Requirements) | MVP? |
|---|---|---|
| Dashboard | Overview Dashboard | Yes |
| Content | Content Studio, Topic Management, Research Library, Draft Review, Publishing Calendar | Yes (Calendar as list view) |
| Analytics | LinkedIn Analytics, Career Analytics | Partial (manual entry + basic tables) |
| Jobs | Job Discovery, Job Matching, Company Intelligence | Yes (Company is P1) |
| Applications | Application Studio, Resume Management, Application Tracker | Tracker + Resume |
| Network | Networking, InMail Management | P1 |
| Interview | Interview Studio | P2 |
| Learning | Learning Intelligence | P2 |
| Knowledge | Personal Knowledge Base | Yes |
| Settings | Settings, Premium Intelligence (plan settings) | Yes |

## 3. Key Page Specifications

### Dashboard
- Input: none. Output: today's new jobs (score ≥ threshold), articles awaiting review, pending approvals, outbox records requiring reconciliation, soon-expiring tokens, recent application status changes, and scheduled-job health.
- Automation: read-only.

### Content › Draft Review (Most Important Human Gate)
```
┌ Topic / Pillar / Type ───────────────────────────── state: in_review ┐
│ [Draft (EN)]                         │ Review panel                    │
│  editable textarea, char count 0/3000│  ✔ citations resolved           │
│  [Chinese reference] toggle          │  ✖ 2 uncited numeric sentences  │
│                                      │  ✔ confidentiality clean        │
│ [Brief] claims C1..Cn + quotes + URL │  ✔ originality 4% (max run 6)   │
│ [Visual] SVG preview + consistency   │  ✖ "I deployed…" needs KB link  │
│                                      │ [Request changes] [Approve]     │
└──────────────────────────────────────┴─────────────────────────────────┘
```
- The Approve button is disabled if any review check fails. The user may override by explicitly acknowledging confirmation and responsibility; record overrides in `workflow_event`.
- Editing after approval automatically returns the draft to drafting and displays a notice.

### Jobs › Job Detail
- Left: original JD with extracted sentences highlighted; click to jump to the corresponding fact. Right: score, dimension bars, matches/gaps/unknowns, four-state visa badge with original text, resume recommendations, and claims that must not be made.
- Actions: Shortlist / Ignore / Create application.

### Knowledge Base
- Table + filters (kind / verification / confidentiality). The edit form requires confidentiality selection; selecting `confidential` automatically disables allowed_* (consistent with DB CHECK).
- Import: official LinkedIn export zip and JSON Resume.

### Settings
- Job preferences (all B2 fields); provider selection with each provider's maximum data classification; LinkedIn authorization and expiry; **subscription plan (show Not configured when unconfirmed, do not assume Premium Career)**; publishing mode (click / schedule + risk explanation).

## 4. State Management and Error Handling

- Persist all state in SQLite; refreshing the page does not lose it. Long-running jobs (LLM generation) show progress via HTMX polling, and job events are recorded in `workflow_event`.
- Display errors inline with retry buttons where applicable; `EgressBlocked` shows the detected category, not the confidential content.
- Access control: single user, localhost only, no login system (DECISION_LOG D-012). Add authentication before any future VPS deployment.
