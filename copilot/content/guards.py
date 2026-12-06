"""Deterministic content guards.

- `scan_confidential`: finds secrets / internal infrastructure identifiers / denylisted names.
  Used both as the LLM *egress gate* (before any text leaves the machine) and as the
  confidentiality review stage of the post pipeline.
- `originality`: n-gram overlap between a draft and its sources (copy/paraphrase detection).

Rules-first on purpose: these checks must work offline, be explainable and be testable.
An LLM classifier may be layered on top later, never instead.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# (name, pattern). Ordered from most to least specific.
_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("anthropic_key", re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{20,}\b")),
    ("openai_key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_\-]{20,}\b")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\b")),
    ("connection_string", re.compile(r"\b(?:mongodb(?:\+srv)?|postgres(?:ql)?|mysql|redis|amqp|kafka)://[^\s'\"]+", re.I)),
    ("password_assignment", re.compile(r"\b(?:password|passwd|pwd|secret|token)\s*[:=]\s*\S+", re.I)),
    ("private_ipv4", re.compile(
        r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b")),
    ("internal_hostname", re.compile(r"\b[a-z0-9\-]+(?:\.[a-z0-9\-]+)*\.(?:internal|corp|local|lan|intra)\b", re.I)),
]

# Public IPs in docs examples (RFC 5737) are fine; private IPs are what leak customer topology.


@dataclass
class Finding:
    kind: str
    match: str
    start: int
    end: int


@dataclass
class ScanResult:
    findings: list[Finding] = field(default_factory=list)

    @property
    def clean(self) -> bool:
        return not self.findings


def scan_confidential(text: str, denylist: list[str] | None = None) -> ScanResult:
    """Return every confidential-looking span. `denylist` = customer/project/host names kept in private/."""
    result = ScanResult()
    taken: list[tuple[int, int]] = []
    for kind, pat in _PATTERNS:
        for m in pat.finditer(text):
            if any(s <= m.start() < e for s, e in taken):
                continue
            taken.append((m.start(), m.end()))
            result.findings.append(Finding(kind, m.group(0), m.start(), m.end()))
    for term in denylist or []:
        if not term.strip():
            continue
        for m in re.finditer(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text, re.I):
            result.findings.append(Finding("denylisted_term", m.group(0), m.start(), m.end()))
    result.findings.sort(key=lambda f: f.start)
    return result


def redact(text: str, denylist: list[str] | None = None) -> tuple[str, int]:
    findings = scan_confidential(text, denylist).findings
    out, last = [], 0
    for f in findings:
        if f.start < last:
            continue
        out.append(text[last:f.start])
        out.append(f"[REDACTED:{f.kind}]")
        last = f.end
    out.append(text[last:])
    return "".join(out), len(findings)


# ---------------- originality ----------------

_WORD = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")


def _ngrams(text: str, n: int) -> set[tuple[str, ...]]:
    words = _WORD.findall(text.lower())
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


@dataclass
class OriginalityResult:
    max_overlap: float          # fraction of draft n-grams found in the most similar source
    worst_source: str | None
    longest_shared_run: int     # longest run of consecutive shared words with any source
    passed: bool


def originality(draft: str, sources: dict[str, str], n: int = 5,
                max_overlap: float = 0.15, max_run: int = 12) -> OriginalityResult:
    """Flag drafts that copy sources. Thresholds are starting points to be calibrated (TEST_PLAN)."""
    d = _ngrams(draft, n)
    best, worst = 0.0, None
    for sid, text in sources.items():
        if not d:
            break
        ov = len(d & _ngrams(text, n)) / len(d)
        if ov > best:
            best, worst = ov, sid
    run = _longest_shared_run(draft, sources.values())
    return OriginalityResult(round(best, 3), worst, run, best <= max_overlap and run <= max_run)


def _longest_shared_run(draft: str, sources) -> int:
    dw = _WORD.findall(draft.lower())
    longest = 0
    for text in sources:
        sw = _WORD.findall(text.lower())
        grams = {}
        # index source 4-grams -> positions, then extend matches greedily
        for i in range(len(sw) - 3):
            grams.setdefault(tuple(sw[i:i + 4]), []).append(i)
        for i in range(len(dw) - 3):
            for j in grams.get(tuple(dw[i:i + 4]), []):
                k = 4
                while i + k < len(dw) and j + k < len(sw) and dw[i + k] == sw[j + k]:
                    k += 1
                longest = max(longest, k)
    return longest
