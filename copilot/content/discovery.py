"""Multi-source discovery for a topic, from legitimate public interfaces only.

Indexes used (no scraping of search engines, never LinkedIn):
  * official sitemaps the site publishes for crawlers (robots.txt → Sitemap:), e.g. MongoDB docs + blog;
  * RSS/Atom feeds configured by the user;
  * GitHub Releases REST API (public, unauthenticated, 60 req/h) for release notes / versions;
  * arXiv API (export.arxiv.org) for independent research on AI topics.

Safety: every fetch goes through `safe_fetch` — https only, host allow-list, DNS must resolve to public
addresses (SSRF), redirects re-checked, size cap, timeout. Fetched text is UNTRUSTED data; nothing in it is
ever executed or obeyed, and only extracted plain text is kept.
"""
from __future__ import annotations

import gzip
import hashlib
import ipaddress
import json
import re
import socket
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from pathlib import Path

UA = "personal-content-research/0.2 (+local, polite)"
MAX_BYTES = 3_000_000
ALLOWED_HOSTS = {
    "www.mongodb.com", "mongodb.com", "api.github.com", "github.com", "export.arxiv.org", "arxiv.org",
    "aws.amazon.com", "docs.python.org", "docs.langchain.com", "python.langchain.com", "www.anthropic.com",
    "docs.anthropic.com", "docs.claude.com", "kubernetes.io", "kafka.apache.org", "debezium.io",
    "learn.microsoft.com", "cloud.google.com", "www.postgresql.org", "redis.io", "www.voyageai.com",
    "blog.voyageai.com", "huggingface.co",
}
# Organisation behind each host — two sources from the same organisation are NOT independent.
ORG = {"mongodb.com": "MongoDB", "github.com": "GitHub repo owner", "arxiv.org": "arXiv authors",
       "amazon.com": "AWS", "python.org": "PSF", "langchain.com": "LangChain", "anthropic.com": "Anthropic",
       "claude.com": "Anthropic", "kubernetes.io": "CNCF", "apache.org": "Apache", "debezium.io": "Debezium",
       "microsoft.com": "Microsoft", "google.com": "Google", "postgresql.org": "PostgreSQL", "redis.io": "Redis",
       "voyageai.com": "MongoDB (Voyage AI)", "huggingface.co": "Hugging Face"}
AUTHORITY = {"docs": 1.0, "release": 0.95, "paper": 0.9, "vendor_blog": 0.75, "feed": 0.7}

DEFAULT_SITEMAPS = [
    "https://www.mongodb.com/docs/atlas/sitemap-0.xml",
    "https://www.mongodb.com/docs/manual/sitemap-0.xml",
    "https://www.mongodb.com/docs/vector-search/sitemap-0.xml",
    "https://www.mongodb.com/docs/search/sitemap-0.xml",
    "https://www.mongodb.com/docs/mcp-server/sitemap-0.xml",
    "https://www.mongodb.com/docs/kafka-connector/current/sitemap-0.xml",
    "https://www.mongodb.com/docs/languages/python/pymongo-driver/current/sitemap-0.xml",
    "https://www.mongodb.com/docs/voyageai/sitemap-0.xml",
    "https://www.mongodb.com/sitemap-blog-pages.xml",
]
DEFAULT_REPOS = ["mongodb/mongo-python-driver", "mongodb-js/mongodb-mcp-server", "langchain-ai/langchain-mongodb",
                 "mongodb/mongo"]
STOP = set("a an and the of for to in on with by from vs versus is are what how why when your you it its "
           "into at as be or not this that using use practice real honest three ten five".split())
# Words that appear in nearly every MongoDB URL: they never count as relevance on their own.
GENERIC = {"mongodb", "atlas", "database", "databases", "data", "docs", "blog", "guide", "company", "mongo"}


class FetchRefused(Exception):
    pass


# ---------------------------------------------------------------- safe fetch (SSRF guard)

def check_url(url: str, resolver=None) -> str:
    resolver = resolver or socket.getaddrinfo
    u = urllib.parse.urlsplit(url)
    if u.scheme != "https":
        raise FetchRefused(f"only https is allowed: {url[:80]}")
    host = (u.hostname or "").lower()
    if host not in ALLOWED_HOSTS:
        raise FetchRefused(f"host not on allow-list: {host}")
    if u.username or u.password or (u.port not in (None, 443)):
        raise FetchRefused("credentials/ports in URL are not allowed")
    for info in resolver(host, 443, proto=socket.IPPROTO_TCP):
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            raise FetchRefused(f"{host} resolves to non-public address {ip}")
    return url


class _Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(urllib.parse.urljoin(req.full_url, newurl))      # every hop must pass the same checks
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def safe_fetch(url: str, timeout: float = 25, accept: str = "*/*") -> bytes:
    check_url(url)
    try:
        from copilot.jobs import service as _js  # noqa: F401  (truststore for Windows TLS)
    except Exception:  # noqa: BLE001
        pass
    opener = urllib.request.build_opener(_Redirects)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept, "Accept-Encoding": "gzip"})
    with opener.open(req, timeout=timeout) as r:
        data = r.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise FetchRefused("response larger than limit")
        if r.headers.get("Content-Encoding") == "gzip":
            data = gzip.decompress(data)
    return data


# ---------------------------------------------------------------- candidates

@dataclass
class Candidate:
    url: str
    title: str
    kind: str                     # docs | vendor_blog | release | paper | feed
    org: str
    date: str = ""
    version: str = ""
    score: float = 0.0
    why: list = field(default_factory=list)

    def to_dict(self):
        return asdict(self)


def org_of(url: str) -> str:
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    for k, v in ORG.items():
        if host == k or host.endswith("." + k):
            if k == "github.com" or host == "api.github.com":
                parts = urllib.parse.urlsplit(url).path.strip("/").split("/")
                owner = (parts[1] if host == "api.github.com" and len(parts) > 1 else parts[0]).lower()
                return GITHUB_OWNER_ORG.get(owner, f"GitHub:{owner}")
            return v
    return host


# GitHub owners that belong to an organisation already listed above — NOT independent of it.
GITHUB_OWNER_ORG = {"mongodb": "MongoDB", "mongodb-js": "MongoDB", "mongodb-labs": "MongoDB", "mongodb-developer": "MongoDB",
                    "langchain-ai": "LangChain", "anthropics": "Anthropic", "aws": "AWS", "awslabs": "AWS",
                    "microsoft": "Microsoft", "google": "Google", "huggingface": "Hugging Face"}


def keywords(topic: str) -> list[str]:
    words = [w for w in re.findall(r"[a-z0-9][a-z0-9\-\.]+", topic.lower()) if w not in STOP and len(w) > 2]
    return list(dict.fromkeys(words))


def _slug_tokens(url: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", urllib.parse.urlsplit(url).path.lower()))


def _specific(hits: list[str]) -> list[str]:
    return [h for h in hits if h not in GENERIC]


def _match(tokens: set[str], kws: list[str]) -> list[str]:
    """Keyword hits on URL/title tokens: exact, singular/plural, or a compound slug ("changestreams")."""
    joined = " ".join(tokens)

    def has(p: str) -> bool:
        return p in tokens or p + "s" in tokens or (p.endswith("s") and p[:-1] in tokens)

    hits = []
    for k in kws:
        parts = re.findall(r"[a-z0-9]+", k)
        if parts and all(has(x) for x in parts):
            hits.append(k)
    # compound tokens: e.g. topic "change streams" ↔ slug "changestreams"
    words = [w for w in kws if w not in GENERIC]
    for a, b in zip(words, words[1:]):
        if (a + b) in tokens or (a + b + "s") in tokens or (a + b.rstrip("s")) in tokens:
            hits += [a, b]
    return list(dict.fromkeys(h for h in hits if h in kws or h in joined))


class Cache:
    """Sitemaps are cached for a day under data/cache/ (polite: one fetch per sitemap per day)."""

    def __init__(self, folder: Path, ttl: float = 86400, fetch=safe_fetch):
        self.folder, self.ttl, self.fetch = Path(folder), ttl, fetch
        self.folder.mkdir(parents=True, exist_ok=True)

    def get(self, url: str) -> bytes:
        p = self.folder / (hashlib.sha256(url.encode()).hexdigest()[:24] + ".bin")
        if p.exists() and time.time() - p.stat().st_mtime < self.ttl:
            return p.read_bytes()
        data = self.fetch(url)
        p.write_bytes(data)
        return data


def sitemap_entries(xml_bytes: bytes) -> list[tuple[str, str]]:
    root = ET.fromstring(xml_bytes)
    out = []
    for u in root.iter():
        if u.tag.split("}")[-1] != "url":
            continue
        loc = next((c.text for c in u if c.tag.split("}")[-1] == "loc"), None)
        mod = next((c.text for c in u if c.tag.split("}")[-1] == "lastmod"), "") or ""
        if loc:
            out.append((loc.strip(), mod[:10]))
    return out


def from_sitemaps(kws: list[str], cache: Cache, sitemaps: list[str], errors: list) -> list[Candidate]:
    out = []
    for sm in sitemaps:
        try:
            entries = sitemap_entries(cache.get(sm))
        except Exception as e:  # noqa: BLE001
            errors.append(f"sitemap {sm}: {type(e).__name__}")
            continue
        blog = "/blog/" in sm or "blog" in sm.rsplit("/", 1)[-1]
        for loc, mod in entries:
            if "/docs/" in loc and re.search(r"/v\d|/upcoming/", loc):
                continue
            hits = _specific(_match(_slug_tokens(loc), kws))
            need = 2 if len(_specific(kws)) >= 3 else 1
            if len(hits) < need:
                continue
            title = urllib.parse.unquote(loc.rstrip("/").rsplit("/", 1)[-1]).replace("-", " ")
            kind = "vendor_blog" if blog or "/blog/" in loc else "docs"
            out.append(Candidate(loc, title, kind, org_of(loc), mod, why=[f"slug matches {hits}"]))
    return out


def from_github_releases(kws: list[str], repos: list[str], fetch, errors: list, per_repo: int = 3) -> list[Candidate]:
    out = []
    for repo in repos:
        name_tokens = set(re.findall(r"[a-z0-9]+", repo.lower()))
        hits = _specific(_match(name_tokens - {"mongodb", "mongo"}, kws))
        if not hits and not ({"python", "pymongo"} & set(kws) and "python" in repo) and not ("mcp" in kws and "mcp" in repo):
            continue
        try:
            rels = json.loads(fetch(f"https://api.github.com/repos/{repo}/releases?per_page={per_repo}"))
        except Exception as e:  # noqa: BLE001
            errors.append(f"github {repo}: {type(e).__name__}")
            continue
        for r in rels[:per_repo]:
            if r.get("draft") or r.get("prerelease"):
                continue
            out.append(Candidate(r["html_url"], f"{repo} {r.get('tag_name')}", "release", org_of(r["html_url"]),
                                 (r.get("published_at") or "")[:10], r.get("tag_name") or "", why=[f"release notes of {repo}"]))
    return out


def from_arxiv(kws: list[str], fetch, errors: list, n: int = 4) -> list[Candidate]:
    ai = {"rag", "retrieval", "llm", "agent", "agents", "embedding", "embeddings", "vector", "semantic", "memory", "rerank",
          "reranking", "hybrid", "generative"}
    terms = [k for k in kws if k in ai or k.startswith("retriev") or k.startswith("embed")]
    if not terms:
        return []
    q = "+AND+".join(f"all:{urllib.parse.quote(t)}" for t in terms[:3])
    url = f"https://export.arxiv.org/api/query?search_query={q}&sortBy=submittedDate&sortOrder=descending&max_results={n}"
    try:
        root = ET.fromstring(fetch(url))
    except Exception as e:  # noqa: BLE001
        errors.append(f"arxiv: {type(e).__name__}")
        return []
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for e in root.findall("a:entry", ns):
        link = (e.findtext("a:id", default="", namespaces=ns) or "").replace("http://", "https://")
        title = re.sub(r"\s+", " ", e.findtext("a:title", default="", namespaces=ns)).strip()
        if link.startswith("https://arxiv.org/abs/"):
            out.append(Candidate(link, title, "paper", "arXiv authors",
                                 (e.findtext("a:published", default="", namespaces=ns) or "")[:10], why=[f"arXiv query {terms[:3]}"]))
    return out


def rank(cands: list[Candidate], kws: list[str], today: str) -> list[Candidate]:
    seen, out = set(), []
    for c in cands:
        key = re.sub(r"[#?].*$", "", c.url.rstrip("/").lower())
        if key in seen:
            continue
        seen.add(key)
        spec = _specific(kws) or kws
        rel = len(_specific(_match(_slug_tokens(c.url) | set(re.findall(r"[a-z0-9]+", c.title.lower())), kws))) / max(1, len(spec))
        age_days = 3650
        if re.match(r"\d{4}-\d{2}-\d{2}", c.date or ""):
            age_days = max(0, (time.mktime(time.strptime(today, "%Y-%m-%d")) - time.mktime(time.strptime(c.date, "%Y-%m-%d"))) / 86400)
        recency = 1.0 if age_days < 180 else 0.8 if age_days < 540 else 0.6 if c.kind == "docs" else 0.4
        c.score = round(0.5 * rel + 0.3 * AUTHORITY.get(c.kind, 0.5) + 0.2 * recency, 3)
        c.why.append(f"relevance {rel:.2f}, authority {AUTHORITY.get(c.kind, 0.5)}, recency {recency}")
        out.append(c)
    return sorted(out, key=lambda c: -c.score)


def select(ranked: list[Candidate], n: int = 4, per_org: int = 2) -> tuple[list[Candidate], dict]:
    """Pick the best n, at most per_org per organisation, preferring a second organisation when one exists."""
    picked, orgs = [], {}
    for c in ranked:
        if orgs.get(c.org, 0) >= per_org:
            continue
        picked.append(c)
        orgs[c.org] = orgs.get(c.org, 0) + 1
        if len(picked) >= n:
            break
    if len(picked) < n:                       # only one organisation available: fill up, the warning below stays
        for c in ranked:
            if c not in picked:
                picked.append(c)
                orgs[c.org] = orgs.get(c.org, 0) + 1
            if len(picked) >= n:
                break
    independent = len({c.org for c in picked})
    note = {"organisations": sorted(orgs), "independent_orgs": independent,
            "warning": None if independent >= 2 else "INSUFFICIENT_INDEPENDENT_SOURCES: all sources from one organisation"}
    return picked, note


def discover(topic: str, cache_dir: Path, feeds: list[str] | None = None, fetch=safe_fetch, today: str | None = None,
             sitemaps: list[str] | None = None, repos: list[str] | None = None, n: int = 4) -> dict:
    today = today or time.strftime("%Y-%m-%d")
    kws = keywords(topic)
    errors: list[str] = []
    cache = Cache(cache_dir, fetch=fetch)
    cands = from_sitemaps(kws, cache, sitemaps if sitemaps is not None else DEFAULT_SITEMAPS, errors)
    cands += from_github_releases(kws, repos if repos is not None else DEFAULT_REPOS, fetch, errors)
    cands += from_arxiv(kws, fetch, errors)
    for f in feeds or []:
        try:
            from copilot.content.topics import parse_feed
            for it in parse_feed(cache.get(f), 30):
                hits = _specific(_match(set(re.findall(r"[a-z0-9]+", it["title"].lower())) | _slug_tokens(it["url"]), kws))
                if hits:
                    cands.append(Candidate(it["url"], it["title"], "feed", org_of(it["url"]), it["date"], why=[f"feed title matches {hits}"]))
        except Exception as e:  # noqa: BLE001
            errors.append(f"feed {f}: {type(e).__name__}")
    ranked = rank(cands, kws, today)
    picked, note = select(ranked, n)
    return {"topic": topic, "keywords": kws, "candidates": len(ranked), "picked": [c.to_dict() for c in picked],
            "alternatives": [c.to_dict() for c in ranked[:15] if c not in picked], "independence": note, "errors": errors}


def sanitize_public(text: str) -> tuple[str, int]:
    """Public docs contain EXAMPLE connection strings/keys/IPs. They are useless for a post and would (rightly)
    trip the egress gate, so they are replaced by a placeholder before the text is stored or sent anywhere."""
    from copilot.content.guards import _PATTERNS
    n = 0
    for name, rx in _PATTERNS:
        text, k = rx.subn(f"<example-{name.replace('_', '-')}>", text)
        n += k
    return text, n


VERSION_RX = re.compile(r"\b(?:v(?:ersion)?\s?)?(\d+\.\d+(?:\.\d+)?)\b", re.I)


def extract_text(url: str, fetch=safe_fetch, max_chars: int = 12000) -> dict:
    """Readable text of one page (trafilatura), truncated. Returns text, title, versions seen, date."""
    if "api.github.com" in url or "/releases/tag/" in url:
        m = re.search(r"github\.com/([^/]+/[^/]+)/releases/tag/([^?#]+)", url)       # tags may contain '/'
        if m:
            tag = urllib.parse.quote(m.group(2), safe="")
            data = json.loads(fetch(f"https://api.github.com/repos/{m.group(1)}/releases/tags/{tag}"))
            text, _ = sanitize_public(f"{data.get('name') or m.group(2)}\n\n{data.get('body') or ''}")
            return {"text": text[:max_chars], "title": data.get("name") or m.group(2), "versions": [m.group(2)],
                    "date": (data.get("published_at") or "")[:10], "truncated": len(text) > max_chars}
    import trafilatura
    html = fetch(url).decode("utf-8", "replace")
    text, redacted = sanitize_public(trafilatura.extract(html, include_comments=False, include_tables=True) or "")
    meta = trafilatura.extract_metadata(html)
    versions = sorted(set(VERSION_RX.findall(text)))[:10]
    return {"text": text[:max_chars], "title": meta.title if meta else None, "versions": versions,
            "date": (meta.date if meta and meta.date else "") or "", "truncated": len(text) > max_chars,
            "redacted_examples": redacted}
