# Deployment Design

## 1. Primary Deployment: Local Windows (Options A/B)

| Item | Configuration |
|---|---|
| Runtime | Python 3.12+ (current environment: 3.13.17), project-local `.venv` |
| Dependencies | `requirements.txt` (current: python-docx, PyYAML, pytest; Phase 1 adds fastapi, uvicorn, jinja2, keyring, cryptography, feedparser) |
| Startup | `start.bat` → `.venv\Scripts\python -m uvicorn copilot.web.app:app --host 127.0.0.1 --port 8000` |
| Data | `data\copilot.db` (WAL mode), `private\` (real resume, denylist), `backups\` |
| Secrets | Windows Credential Manager (`keyring`): API keys, Fernet key; `.env` contains only non-secret settings |
| Scheduling | Windows Task Scheduler, one task per job, action `.venv\Scripts\python.exe -m copilot.cli <cmd>`; leave "Run whether user is logged on or not" unchecked (avoid storing passwords), run as the logged-in user |
| Disk encryption | BitLocker (user confirmation, OPEN_ITEMS) |

Not required: WSL, Docker, Node.js, Java, Graphviz (diagrams generated in pure Python; Graphviz optional if present).

## 2. Backup and Restore

- Daily `copilot db backup` → `backups\copilot-YYYYMMDD.db` (sqlite3 online backup API, consistent even while running); retain 30 copies.
- Consider synchronizing `private\` and `backups\` to the user's own encrypted cloud folder (OneDrive Personal Vault, etc.), **not** GitHub.
- Monthly restoration drill: `copilot db restore backups\<file>` into a temporary path → run `PRAGMA integrity_check` and compare counts (TEST_PLAN T-REL-05).

## 3. CI (GitHub Actions, Phase 1)

```yaml
# .github/workflows/ci.yml (planned)
on: [push, pull_request]
jobs:
  test:
    runs-on: windows-latest        # Matches actual runtime environment
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: pip install -r requirements.txt
      - run: python -m pytest
      - run: pip install pip-audit && pip-audit -r requirements.txt
```

- CI runs mock tests only; **no secrets** are included; no calls to LinkedIn or LLMs.
- GitHub secret scanning for private personal repos was unavailable in the research (PARTIALLY VERIFIED); local pre-commit scanning is therefore P0.

## 4. Optional Cloud (Option C, Not Required)

Only needed when scheduled jobs must run even while the computer is off:
- Small VPS (Linux) + systemd timer instead of Task Scheduler; same CLI.
- Keep SQLite (single user), or switch to MongoDB Atlas to demonstrate MongoDB/Vector Search.
- Additional requirements: host hardening, HTTPS, OAuth redirect URI, server secret management, and backup encryption. See COST_ANALYSIS for cost and risk.
- Do not place the real resume and KB in the cloud unless this hardening is complete.

## 5. Logging / Monitoring

- `logs\YYYY-MM-DD.log` (JSON lines: time, job, result, elapsed time, errors), retain 90 days.
- Dashboard shows last scheduled job results, pending outbox/reconciliation counts, token days remaining, LLM calls and blocked calls (from `llm_audit`).
- No external monitoring service (single-user tool).
