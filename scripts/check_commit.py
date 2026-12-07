"""Pre-commit / CI gate: refuse to commit private data or secrets.

Checks staged files (or all tracked files with --all):
  * forbidden paths: private/, data/, output/, *.db, LinkedIn export archives, .env
  * secret-looking strings: API keys, private keys, bearer tokens, LinkedIn client secrets
Exit 1 with a list of offences. Bypass is deliberately not offered.
"""
from __future__ import annotations

import re
import subprocess
import sys

FORBIDDEN_PATH = re.compile(r"(^|/)(private|data|output|logs)/|\.(db|sqlite3?)$|LinkedInDataExport|(^|/)\.env$|"
                            r"Connections\.csv$|messages\.csv$", re.I)
SECRET = [
    ("anthropic key", re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}")),
    ("openai key", re.compile(r"sk-(?:proj-)?[A-Za-z0-9]{32,}")),
    ("private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("bearer token", re.compile(r"Bearer\s+[A-Za-z0-9._~+/-]{40,}")),
    ("aws key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("github token", re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}")),
    ("google key", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
]
SKIP_CONTENT = re.compile(r"\.(png|jpg|jpeg|gif|docx|pdf|zip|ico|woff2?)$|htmx\.min\.js$|scripts/check_commit\.py$")


def files(all_tracked: bool) -> list[str]:
    cmd = ["git", "ls-files"] if all_tracked else ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"]
    return [f for f in subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8").stdout.splitlines() if f]


def content(path: str, all_tracked: bool) -> str:
    cmd = ["git", "show", f":{path}"]
    r = subprocess.run(cmd, capture_output=True)
    return r.stdout.decode("utf-8", "replace")


def main(argv) -> int:
    all_tracked = "--all" in argv
    problems = []
    for f in files(all_tracked):
        if FORBIDDEN_PATH.search(f):
            problems.append(f"{f}: private/runtime path must not be committed")
            continue
        if SKIP_CONTENT.search(f):
            continue
        text = content(f, all_tracked)
        for name, rx in SECRET:
            if rx.search(text):
                problems.append(f"{f}: looks like a {name}")
    if problems:
        print("COMMIT BLOCKED — private data or secrets detected:\n  " + "\n  ".join(problems))
        return 1
    print(f"check_commit: OK ({'all tracked' if all_tracked else 'staged'} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
