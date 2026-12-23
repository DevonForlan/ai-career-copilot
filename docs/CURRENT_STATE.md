# Current State

> Last updated: 2026-12-09 (Round 4) | Stage: **Phase 1–6 + Round 4 (real article E2E, multi-source discovery, OCR, deduplication, Master Resume, daily background workflow)** | Tracking: GitHub Issue #2

## In One Sentence

A local web console (`start.bat`, 127.0.0.1 only, Traditional Chinese interface). Content Studio can automatically search public official sources for a topic, then research, draft original English content, verify claims, create technical diagrams, produce a Traditional Chinese reference translation, and review the output before generating a post **awaiting your approval** (Claude Code CLI actually generated six articles, sending public data only). Resume capabilities include local OCR, reversible bilingual deduplication, bilingual Master Resume DOCX/PDF, and ATS tests passed with four parsers. The system also includes 8,964 real openings at 60 companies, rules:v2 + rubric-v4, a daily background workflow (Task Scheduler + pythonw, no window), and an `/ops` page aggregating real, mock, unauthorized, and pending states. LinkedIn authorization and the official export remain unavailable.

## Startup

1. Double-click `start.bat` → <http://127.0.0.1:8000/>; closing the window stops it.
2. The daily workflow is registered as `AI Career Copilot - daily` (08:30 every day, no window); manually trigger from `/ops` or `python -m copilot.cli daily`.
3. See [`OPERATIONS_MANUAL.md`](OPERATIONS_MANUAL.md) for complete instructions.

## Pages

Dashboard | Knowledge Base (deduplication review, Master Resume, LinkedIn import) | Jobs | Content (automatic topic selection + one-click generation, background job progress) | Applications | Resume | Insights | Career Coach | Outbox | Premium | Integrations | **Operations** (status labels, daily workflow, logs, background jobs) | Settings

## Real vs Mock (2026-12-09)

| Integration | Status |
|---|---|
| Greenhouse / Lever / Ashby public APIs | **Real:** 60/60 companies, 8,964 open jobs (daily workflow tested) |
| Public source discovery (official sitemap, GitHub Releases, arXiv, RSS) | **Real:** SSRF protection, allowlist, independence assessment |
| Content-generation LLM (public data) | **Real:** `claude_cli` (claude-sonnet-5-5), six articles for US$1.16 total; monthly cap US$5 |
| Private-data LLM (resume/cover letter refinement) | **MOCK/local rules** (no external LLM; optional Ollama not installed) |
| OCR | **Real:** Windows built-in OCR (local) |
| Deduplication embeddings | **Real:** local ONNX model (offline) |
| LinkedIn publishing / image uploads | **Unauthorized**; dry run + MockTransport; LinkedIn API never called |
| LinkedIn data export | **Pending** (not present in Downloads or private/) |
| Gmail | **Mock**; Calendar uses .ics (real and usable) |

## Latest Test Results

See [`TEST_REPORT_R4.md`](TEST_REPORT_R4.md).

- `pytest` → **208 passed** (Round 3: 134)
- Web smoke: 19 pages return 200; external Host / cross-site POST return 403; migrations 5
- Daily workflow (scheduled trigger): 271 seconds, exit 0; 2,130 pass hard filters after scoring, 441 score ≥60, nine score ≥75
- Article E2E: six articles; five passed all automated gates; three had two independent organizational sources
- Application workflow E2E: three real openings (synthetic persona), no submissions
- Master Resume ATS: both languages passed all four parsers

## Known Issues

- Article #4 failed automatic gates (retained); articles #2/#4/#5 have only official MongoDB sources.
- 26 high-confidence deduplication groups were automatically merged without your confirmation (reversible); 13 await review.
- Master Resume is based entirely on unverified records; 6.0 years of full-time experience is a calculated value awaiting your confirmation.
- Matching still lacks user preference annotations (T-05); E2E indicates weak title relevance (customer-service/accounting jobs scored too highly).
- LLM cross-checking is not independent verification; quality evaluator calibrated against synthetic data.

## Next Steps

See [`NEXT_STEPS.md`](NEXT_STEPS.md) and [`OPEN_ITEMS.md`](OPEN_ITEMS.md) §A0 for item-level status.
