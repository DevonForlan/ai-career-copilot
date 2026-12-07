"""LLM provider interface.

Design (DECISION_LOG D-005): a thin in-house Protocol + one adapter per vendor using the
vendor's official SDK, instead of a framework. Every call goes through `EgressGate`, which
blocks or redacts confidential text and writes an audit row BEFORE anything leaves the machine.
Mock provider is deterministic so tests never need the network or a key.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
from dataclasses import dataclass
from typing import Protocol

from copilot.content.guards import redact, scan_confidential


@dataclass
class LLMRequest:
    purpose: str                    # e.g. "jd_extract", "post_draft" — logged in llm_audit
    system: str
    prompt: str
    json_schema: dict | None = None  # request structured output when supported
    max_tokens: int = 1024
    data_level: str = "personal"     # highest classification of any record in the payload (public < personal < private)


# Classification order (confidential/secret never leave the machine — schema CHECK + scanner).
LEVELS = ["public", "personal", "private", "confidential", "secret"]


@dataclass
class LLMResponse:
    text: str
    model: str
    provider: str
    cost_usd: float | None = None


class BudgetExceeded(Exception):
    pass


class LLMProvider(Protocol):
    name: str
    is_local: bool                  # local providers (Ollama) skip egress redaction but still audit

    def complete(self, req: LLMRequest) -> LLMResponse: ...


class EgressBlocked(Exception):
    pass


class EgressGate:
    """Wraps a provider. mode='block' refuses confidential input; mode='redact' masks it."""

    def __init__(self, provider: LLMProvider, conn: sqlite3.Connection | None = None,
                 denylist: list[str] | None = None, mode: str = "block", monthly_cap_usd: float | None = None):
        self.provider, self.conn, self.denylist, self.mode = provider, conn, denylist or [], mode
        self.monthly_cap_usd = monthly_cap_usd

    def complete(self, req: LLMRequest) -> LLMResponse:
        payload = req.system + "\n" + req.prompt
        redactions, blocked = 0, 0
        # Per-provider ceiling, e.g. Gemini free tier (prompts used for training/human review) = "public" only.
        ceiling = getattr(self.provider, "max_data_level", "local" if self.provider.is_local else "private")
        if ceiling != "local" and LEVELS.index(req.data_level) > LEVELS.index(ceiling):
            self._audit(req, payload, 0, 1)
            raise EgressBlocked(f"data level '{req.data_level}' exceeds provider ceiling '{ceiling}'")
        if not self.provider.is_local:
            scan = scan_confidential(payload, self.denylist)
            if not scan.clean:
                if self.mode == "block":
                    blocked = 1
                    self._audit(req, payload, len(scan.findings), blocked)
                    kinds = sorted({f.kind for f in scan.findings})
                    raise EgressBlocked(f"confidential content detected: {kinds}")
                req = LLMRequest(req.purpose, redact(req.system, self.denylist)[0],
                                 redact(req.prompt, self.denylist)[0], req.json_schema, req.max_tokens, req.data_level)
                redactions = len(scan.findings)
        if self.monthly_cap_usd is not None and self.conn is not None and not self.provider.is_local:
            spent = month_spend(self.conn)
            if spent >= self.monthly_cap_usd:
                self._audit(req, payload, redactions, 1)
                raise BudgetExceeded(f"monthly LLM budget reached (${spent:.2f} of ${self.monthly_cap_usd:.2f})")
        row = self._audit(req, payload, redactions, blocked)
        try:
            resp = self.provider.complete(req)
        except Exception:
            self._finish(row, None, False)
            raise
        self._finish(row, resp.cost_usd, True)
        return resp

    def _audit(self, req: LLMRequest, payload: str, redactions: int, blocked: int) -> int | None:
        if self.conn is None:
            return None
        cur = self.conn.execute(
            "INSERT INTO llm_audit(provider, model, purpose, payload_sha256, redactions, blocked) VALUES (?,?,?,?,?,?)",
            (self.provider.name, getattr(self.provider, "model", None), req.purpose,
             hashlib.sha256(payload.encode()).hexdigest(), redactions, blocked))
        return cur.lastrowid

    def _finish(self, row: int | None, cost: float | None, ok: bool) -> None:
        if self.conn is not None and row is not None:
            try:
                self.conn.execute("UPDATE llm_audit SET cost_usd=?, ok=? WHERE id=?", (cost, int(ok), row))
            except sqlite3.OperationalError:      # pre-003 schema in old tests
                pass


def month_spend(conn) -> float:
    try:
        r = conn.execute("""SELECT COALESCE(SUM(cost_usd),0) FROM llm_audit
                            WHERE strftime('%Y-%m', at) = strftime('%Y-%m','now')""").fetchone()
        return float(r[0])
    except sqlite3.OperationalError:
        return 0.0


class MockLLM:
    """Deterministic stand-in. Returns canned JSON for schema requests, echo-style text otherwise."""
    name, is_local, model = "mock", True, "mock-1"

    def __init__(self, canned: dict[str, str] | None = None):
        self.canned = canned or {}
        self.calls: list[LLMRequest] = []

    def complete(self, req: LLMRequest) -> LLMResponse:
        self.calls.append(req)
        if req.purpose in self.canned:
            return LLMResponse(self.canned[req.purpose], self.model, self.name)
        if req.purpose == "research_brief":
            return LLMResponse(json.dumps(_mock_extractive_brief(req.prompt)), self.model, self.name)
        if req.purpose == "post_draft":
            return LLMResponse(_mock_template_draft(req.prompt), self.model, self.name)
        if req.json_schema is not None:
            return LLMResponse(json.dumps({"mock": True, "purpose": req.purpose}), self.model, self.name)
        return LLMResponse(f"[mock:{req.purpose}] " + req.prompt[:200], self.model, self.name)


_SRC_RX = re.compile(r'<source id="([^"]+)">\n(.*?)\n</source>', re.S)


def _mock_extractive_brief(prompt: str, per_source: int = 3) -> dict:
    """No model: pick informative sentences verbatim (so quote verification passes). Labelled MOCK."""
    claims = []
    for sid, text in _SRC_RX.findall(prompt):
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if 40 <= len(s.strip()) <= 300]
        sents.sort(key=lambda s: (not re.search(r"\d", s), -len(s)))   # prefer concrete sentences
        for s in sents[:per_source]:
            claims.append({"claim": s, "source_id": sid, "quote": s, "kind": "fact"})
    topic = re.search(r"TOPIC: (.*)", prompt)
    return {"claims": claims, "angles": [f"[MOCK] Explain {topic.group(1) if topic else 'the topic'} with the cited facts"]}


def _mock_template_draft(prompt: str) -> str:
    topic = re.search(r"TOPIC: (.*)", prompt)
    claims = re.findall(r"^\[(C\d+)\] (.*?) \(source (\S+)\)$", prompt, re.M)
    lines = ["[MOCK DRAFT — no LLM configured. Rewrite in your own words before approving.]", "",
             topic.group(1) if topic else "Untitled", ""]
    lines += [f"• {c[1]} [{c[0]}]" for c in claims[:5]]
    lines += ["", "What has your experience been?", "", "References"]
    lines += [f"[{c[0]}] {c[2]}" for c in claims[:5]]
    return "\n".join(lines)


class AnthropicLLM:
    """Real adapter (not exercised by tests). Requires `pip install anthropic` and ANTHROPIC_API_KEY."""
    name, is_local = "anthropic", False

    def __init__(self, model: str = "claude-opus-5-5", api_key: str | None = None):
        import anthropic  # imported lazily so the package works without the SDK
        self.model = model
        # api_key from Windows Credential Manager when configured; otherwise the SDK resolves
        # ANTHROPIC_API_KEY or an `ant auth login` profile.
        self.client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()

    def complete(self, req: LLMRequest) -> LLMResponse:
        kwargs = {}
        if req.json_schema is not None:
            # Structured outputs: output_config.format guarantees schema-valid JSON in the text block.
            kwargs["output_config"] = {"format": {"type": "json_schema", "schema": req.json_schema}}
        msg = self.client.messages.create(model=self.model, max_tokens=req.max_tokens, system=req.system,
                                          messages=[{"role": "user", "content": req.prompt}], **kwargs)
        if msg.stop_reason == "refusal":
            raise RuntimeError(f"model refused ({getattr(msg.stop_details, 'category', None)})")
        text = "".join(b.text for b in msg.content if b.type == "text")
        return LLMResponse(text, self.model, self.name)


class OllamaLLM:
    """Local model via Ollama's HTTP API — data never leaves the machine (set OLLAMA_NO_CLOUD=1 on the server)."""
    name, is_local = "ollama", True

    def __init__(self, model: str, base_url: str = "http://localhost:11434", timeout: float = 300):
        self.model, self.base_url, self.timeout = model, base_url.rstrip("/"), timeout

    def complete(self, req: LLMRequest) -> LLMResponse:
        import urllib.request
        body = {"model": self.model, "stream": False,
                "messages": [{"role": "system", "content": req.system}, {"role": "user", "content": req.prompt}]}
        if req.json_schema is not None:
            body["format"] = req.json_schema
        r = urllib.request.Request(self.base_url + "/api/chat", data=json.dumps(body).encode(),
                                   headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(r, timeout=self.timeout) as resp:
            data = json.loads(resp.read())
        return LLMResponse(data["message"]["content"], self.model, self.name)


class ClaudeCodeCLI:
    """Claude Code in headless mode (`claude -p --output-format json`) using the user's own Claude Code login.

    Ceiling is PUBLIC data only: the login may belong to an organisation account, and org policy forbids
    sending personal (PDPA) or confidential data. No tools, no MCP servers, no session saved, run from an
    empty temp directory so no project CLAUDE.md / settings are loaded. Per-call `--max-budget-usd` cap.
    Research and limits: docs/research/CLAUDE_CODE_HEADLESS_RESEARCH.md (D-026).
    """
    name, is_local, max_data_level = "claude_cli", False, "public"

    def __init__(self, model: str = "", exe: str = "claude", timeout: float = 180, per_call_usd: float = 0.5, runner=None):
        import shutil
        self.model, self.timeout, self.per_call_usd = model, timeout, per_call_usd
        self.exe = shutil.which(exe) or exe
        self.runner = runner            # injectable for tests: (cmd, input, timeout) -> (returncode, stdout, stderr)

    def command(self, req: LLMRequest) -> list[str]:
        cmd = [self.exe, "-p", "--output-format", "json", "--tools", "", "--strict-mcp-config",
               "--no-session-persistence", "--max-budget-usd", str(self.per_call_usd), "--system-prompt", req.system]
        if self.model:
            cmd += ["--model", self.model]
        return cmd

    def complete(self, req: LLMRequest) -> LLMResponse:
        prompt = req.prompt
        if req.json_schema is not None:
            prompt += "\n\nReturn ONLY a JSON object matching this JSON Schema, no prose:\n" + json.dumps(req.json_schema)
        rc, out, err = (self.runner or _run_subprocess)(self.command(req), prompt, self.timeout)
        try:
            data = json.loads(out)
        except (json.JSONDecodeError, TypeError):
            raise RuntimeError(f"claude CLI returned non-JSON output (exit {rc}): {(err or out or '')[:200]}")
        if rc != 0 or data.get("is_error"):
            raise RuntimeError(f"claude CLI error (exit {rc}, subtype {data.get('subtype')}): {str(data.get('result'))[:200]}")
        text = data.get("result") or ""
        if req.json_schema is not None:
            m = re.search(r"\{.*\}", text, re.S)
            text = m.group(0) if m else text
        return LLMResponse(text, data.get("model") or self.model or "claude-code-default", self.name, data.get("total_cost_usd"))


def _run_subprocess(cmd: list[str], stdin: str, timeout: float) -> tuple[int, str, str]:
    import subprocess
    import tempfile
    # ignore_cleanup_errors: on Windows a lingering child process can still hold the folder for a moment.
    with tempfile.TemporaryDirectory(prefix="copilot-llm-", ignore_cleanup_errors=True) as cwd:
        # Without ANTHROPIC_API_KEY the CLI uses the user's own Claude Code login; with it, -p mode would silently
        # switch to pay-per-token API billing (research doc). Dropping it prevents accidental charges.
        env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}
        p = subprocess.run(cmd, input=stdin, capture_output=True, text=True, encoding="utf-8", timeout=timeout, cwd=cwd, env=env)
    return p.returncode, p.stdout, p.stderr


def from_settings(conn) -> tuple[LLMProvider, str]:
    """Build the configured provider. Returns (provider, label). Falls back to mock with a reason."""
    from copilot import secrets, settings
    p = settings.get(conn, "providers")
    kind = p.get("llm", "mock")
    if kind == "anthropic":
        try:
            key = secrets.get("anthropic_api_key")
        except secrets.SecretStoreUnavailable:
            key = None
        if not key and not os.getenv("ANTHROPIC_API_KEY"):
            return MockLLM(), "mock (Anthropic selected but no API key configured)"
        try:
            return AnthropicLLM(p.get("llm_model") or "claude-opus-5-5", key), f"anthropic:{p.get('llm_model')}"
        except ImportError:
            return MockLLM(), "mock (anthropic SDK not installed: pip install anthropic)"
    if kind == "claude_cli":
        import shutil
        if not shutil.which("claude"):
            return MockLLM(), "mock (Claude Code CLI not found on PATH)"
        return ClaudeCodeCLI(p.get("claude_cli_model") or "", per_call_usd=float(p.get("per_call_usd") or 0.5)), \
            "claude_cli (public data only)"
    if kind == "ollama" and p.get("ollama_model"):
        return OllamaLLM(p["ollama_model"], p.get("ollama_url") or "http://localhost:11434"), f"ollama:{p['ollama_model']}"
    return MockLLM(), "mock"


def from_env() -> LLMProvider:
    kind = os.getenv("LLM_PROVIDER", "mock")
    if kind == "anthropic":
        # Per-purpose model routing (e.g. a cheaper model for bulk JD extraction) is a user cost
        # decision recorded in COST_ANALYSIS; the default here is the current Opus.
        return AnthropicLLM(os.getenv("LLM_MODEL", "claude-opus-5-5"))
    return MockLLM()
