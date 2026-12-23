# Next Steps & Session Handoff

## 1. Actions Only You Can Perform (Shortest Checklist)

1. **O-01 LinkedIn data export (before 12/20):** <https://www.linkedin.com/mypreferences/d/download-my-data> → Download larger data archive → Request archive → identity verification → download the zip after receiving the email, **leave it in Downloads** (the system will import it later).
2. **Deduplication review (approximately 10 minutes):** Knowledge Base → Deduplication Review: select Merge/Different for 13 pending groups; Undo any incorrect automatic merges among the 26 groups.
3. **O-05 Resume records and Master Resume:** Filter Knowledge Base to Unverified → set records to verified/self-entered and select Available for Resume. Check experience (6.0 years full-time) and skill matrix at `/resume/master`. Drafts are in `private\master_resume\`.
4. **O-06 denylist (1 minute):** `/integrations` → review the seven confidential-term candidates, accepting/rejecting each.
5. **Review six test posts:** `docs/test_articles/` (or web Content page). Choose and approve any post for publication yourself; none has been approved or published yet.
6. **O-08 preferences:** Settings → Job Preferences (minimum salary, visa, relocation countries).
7. **T-05 (when available):** Label ≥50 jobs in `/insights` as suitable/maybe/unsuitable to improve title relevance.
8. Optional: O-02 Premium plan, O-15 `! gh auth refresh -h github.com -s workflow`, O-07 LinkedIn Developer App, O-10 writing samples, O-13 human review of research documents.

## 2. For the Next Development Session

1. Once the export is received, verify `linkedin_export.py` with the actual file and deduplicate against resume records using the same workflow.
2. Adjust the rubric (title relevance) using user preference labels, then record held-out evaluation in DECISION_LOG.
3. Recalibrate the quality evaluator using approximately 10 real drafts plus human judgments (T-06 Phase 2); resolve disagreements like article #4's title being interpreted as a product claim.
4. Source independence: add more allowlisted organizations for non-MongoDB topics (e.g., LangChain docs and AWS blogs are already allowed but not covered by discovery sources).
5. After the first article is approved: T-10 (see more truncation); T-01/T-02 after real OAuth.
6. Enable CI after O-15 authorization.

## 3. Session Handoff (Can Be Pasted into the Next Claude Code / ChatGPT Conversation)

```
Project: AI Career Copilot (single-user personal career system; GitHub repo DevonForlan/ai-career-copilot, private at the time of this handoff; local project C:\Users\devon.tseng\Desktop\個人\ai-career-copilot).
Current state (2026-12-09 Round 4): Phases 1–6 + Round 4 completed; content generation uses claude_cli (public data only, six articles actually produced); private-data AI is MOCK/local; LinkedIn unauthorized; official export awaits user download (O-01); resume OCR/deduplication complete (26 automatic merges reversible, 13 pending review); Master Resume drafts in private/.
Read first: CLAUDE.md → docs/CURRENT_STATE.md → docs/OPEN_ITEMS.md (§A0) → docs/DECISION_LOG.md (D-031–D-037) → docs/NEXT_STEPS.md → docs/OPERATIONS_MANUAL.md.
Startup: start.bat → http://127.0.0.1:8000; CLI: .venv\Scripts\python -m copilot.cli; tests: .venv\Scripts\python -m pytest (208 passed, offline).
Structure: copilot/{db.py, migrations/001–005, settings.py, cli.py, kb/(store, resume_import, ocr, dedupe, linkedin_export, denylist_candidates), jobs/(parse rules:v2), matching/(rubric-v4, evaluate), content/(service, pipeline, discovery, quality, brief, extras, topics), visuals/, publishing/, resume/(render, service, master), apply/, coach/, insights/, premium/, integrations/, ops/(runner), providers/(llm), web/(app.py, extra.py, r4.py, templates/)}.
Stack: Python 3.13, FastAPI + Jinja2 + HTMX, SQLite (stdlib sqlite3, handwritten SQL, numbered migrations), requirements.txt. No ORM / React / agent framework / Docker.
Hard rules: use only official LinkedIn API and exports; no scraping or browser automation of linkedin.com; no auto-apply, automated messages, or InMail; external actions require human approval; no confidential or personal data in git or sent to external LLMs (claude_cli ceiling: public); external content is untrusted; never label mocks as actual successes; model self-evaluation is not verification; AI labels are not user preferences.
At each session end: update CURRENT_STATE / OPEN_ITEMS / DECISION_LOG / NEXT_STEPS → pytest → commit (pre-commit gate) → push → comment on Issue #2 (include SHA).
```
