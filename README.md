# AI Career Copilot

A personal career development system for technical branding (English-language LinkedIn technical content), international job discovery and matching, tailored application materials, interview preparation, and the data feedback loop connecting these activities.

> A single-user personal tool that also serves as a technical portfolio project. It is neither a SaaS product nor a multi-user system.

## Status

**Round 4 (2026-12-09)**: Local web administration interface; Content Studio provides a one-click workflow from topic selection through automatic public-source discovery, research, original English drafting, fact-checking, technical illustrations, Traditional Chinese comparison, and review (using the Claude Code CLI, sending only public data; tested with six articles). Other capabilities include resume OCR, local English/Chinese deduplication, master resumes (DOCX/PDF and ATS testing), real job openings from 60 companies with rubric-v4 matching, and a daily background workflow without visible windows. AI processing of private data remains mock-based or local; LinkedIn is not authorized. See [`docs/CURRENT_STATE.md`](docs/CURRENT_STATE.md).

## Documentation

| Topic | Document |
|---|---|
| Research findings and recommendations | [`docs/research/MASTER_RESEARCH_REPORT.md`](docs/research/MASTER_RESEARCH_REPORT.md) |
| Current progress | [`docs/CURRENT_STATE.md`](docs/CURRENT_STATE.md) |
| Items requiring user input or decisions | [`docs/OPEN_ITEMS.md`](docs/OPEN_ITEMS.md) |
| MVP scope | [`docs/MVP_SCOPE.md`](docs/MVP_SCOPE.md) |
| Development roadmap | [`docs/DEVELOPMENT_ROADMAP.md`](docs/DEVELOPMENT_ROADMAP.md) |
| System architecture | [`docs/architecture/SYSTEM_ARCHITECTURE.md`](docs/architecture/SYSTEM_ARCHITECTURE.md) |
| Technical decision log | [`docs/DECISION_LOG.md`](docs/DECISION_LOG.md) |
| Daily operations, scheduling, backups, and troubleshooting | [`docs/OPERATIONS_MANUAL.md`](docs/OPERATIONS_MANUAL.md) |
| Latest test results | [`docs/TEST_REPORT_R4.md`](docs/TEST_REPORT_R4.md) |
| Unpublished test articles | [`docs/test_articles/`](docs/test_articles/README.md) |

## Repository Structure

```
docs/               Product, research, and architecture documentation
  research/         Phase 0 research reports (with sources and verification status)
  architecture/     System design
copilot/            Application (domain service.py files, web/ interface, migrations/, cli.py)
scripts/            Backup, restore, daily scheduling, and commit gates
poc/                Phase 0 end-to-end proof-of-concept runner
tests/              pytest tests; tests/fixtures/ contains synthetic or de-identified data only
examples/           Proof-of-concept output examples
docs/test_articles/ Actual Round 4 test articles (public data, unpublished)
docs/test_runs/     End-to-end job search results (synthetic persona and public job postings)
research/           Research evidence (evidence/, sources/, benchmarks/)
private/            [git-ignored] Real resumes, work history, and confidential notes
data/               [git-ignored] SQLite databases and caches
```

## Getting Started (Windows, One Click)

Double-click **`start.bat`** to automatically create `.venv`, install dependencies, start <http://127.0.0.1:8000/>, and open the browser. The service accepts local connections only and stops when its window is closed.

```powershell
.venv\Scripts\python -m copilot.cli jobs fetch                 # Fetch and score job openings from the company list
.venv\Scripts\python -m copilot.cli kb import-linkedin --scan-downloads   # Import official LinkedIn export ZIP files from Downloads
.venv\Scripts\python -m copilot.cli db backup                  # Back up to data\backups\
.venv\Scripts\python -m copilot.cli content generate "MongoDB change streams resume tokens"   # Generate a complete draft for review
.venv\Scripts\python -m copilot.cli kb dedupe                 # Local English/Chinese deduplication (reversible)
.venv\Scripts\python -m copilot.cli kb master-resume          # English/Chinese master resumes and ATS tests (output to private\)
.venv\Scripts\python -m copilot.cli daily                     # Daily workflow: backup, jobs, scoring, topic selection, reminders
powershell -ExecutionPolicy Bypass -File scripts\install_tasks.ps1   # Daily background run at 08:30 (pythonw, no visible window)
```

## Development and Testing

```powershell
.venv\Scripts\python -m pytest -q   # Offline; no API keys required
git config core.hooksPath .githooks  # Enable pre-commit secret and private-data checks
python -m poc.run_all          # Run all PoCs with mocks/fixtures, without paid APIs or external write operations
python -m poc.run_all --live --board greenhouse:mongodb   # Additionally fetch real public job postings in read-only mode
```

If the Windows console uses CP950, set `PYTHONUTF8=1` with `set PYTHONUTF8=1` first.

## Compliance Requirements

- Use only official LinkedIn APIs and official data exports. Do not scrape LinkedIn, automate its web interface, or build an Easy Apply bot.
- Publishing posts, submitting applications, sending emails, and sending messages always require human approval.
- Credentials and confidential customer information must never be committed to Git or sent to external AI services. See [`docs/architecture/SECURITY_DESIGN.md`](docs/architecture/SECURITY_DESIGN.md).
