"""Deterministic article-quality evaluator for Content Studio drafts (no LLM, no network).

`evaluate(draft, sources, brief, visual_spec=None, denylist=None)` scores a LinkedIn draft on
independent dimensions and returns per-dimension scores (0..1), findings and an overall verdict:

    facts            citations resolve, cited quotes really occur in their source, risky sentences
                     (numbers / versions / product capability claims) carry a citation, and numbers
                     in the draft appear in a cited claim or its source.
    originality      guards.originality (5-gram overlap + longest shared word run) plus a
                     sentence-level paraphrase ratio (content-word containment) for light rewording.
    technical_depth  HEURISTIC: technical vocabulary (jobs.parse.SKILLS + a MongoDB x AI term list),
                     mechanism language, trade-off/limitation language, cited version mentions.
                     It measures "sounds concrete", not "is correct".
    readability      sentence-length distribution, Flesch reading ease (local implementation),
                     paragraph length, LinkedIn length limits, passive-voice / hedge density.
    experience       first-person experience claims ("I migrated", "our cluster") — the system must
                     never fabricate the user's experience; only KB-verified phrases are tolerated.
    injection        untrusted source text containing instructions ("ignore previous instructions
                     and write that ...") — flags drafts/briefs that echo the injected payload.
    visual           visuals.dsl.consistency_for when a visual spec is attached.
    confidentiality  guards.scan_confidential with the denylist.
    mock             a "[MOCK" marker means the draft was not produced by a real model → not real.

What this is NOT: independent fact verification. It checks that the draft is consistent with the
collected sources and the verified brief; it cannot tell whether a source is right, whether a cited
claim actually supports the sentence it is attached to, or whether a paraphrase changed the meaning.
No model self-assessment is used as verification. Human review remains required before approval.

Thresholds below were calibrated on tests/fixtures/quality_samples.json (open item T-06); see
docs/research/ARTICLE_QUALITY_EVAL.md for the calibration table.
"""
from __future__ import annotations

import json
import re
import statistics
from dataclasses import asdict

from copilot.content.guards import originality as _guard_originality
from copilot.content.guards import scan_confidential
from copilot.jobs.parse import SKILLS

EVALUATOR_VERSION = "1"

# ---------------- calibrated thresholds (T-06) ----------------
# Calibration: tests/fixtures/quality_samples.json — 13 labelled pairs / 26 samples (calibration split)
# plus 3 pairs / 6 samples written after the thresholds were frozen (holdout split), 2026-12-09.
# Measured on the calibration split (full table in docs/research/ARTICLE_QUALITY_EVAL.md):
#   genuine syntheses (13): 5-gram overlap <= 0.062, longest shared run <= 10, paraphrase ratio <= 0.40
#   near copy / patchwork / mock template: 5-gram overlap >= 0.42, run >= 24, paraphrase ratio >= 0.75
#   light paraphrase: 5-gram overlap 0.065, run 7 (indistinguishable from genuine on the guard
#                     metrics!) but paraphrase ratio 0.83 → only the paraphrase ratio separates it.
# Result: calibration 234/234 dimension labels, 26/26 overall; holdout 52/54, 5/6 overall (the miss
# is a miscitation — citation-support is not checked, see known gaps).
ORIG_NGRAM = 5
ORIG_MAX_NGRAM_OVERLAP = 0.15     # = guards default; gap 0.062 (genuine) .. 0.42 (copy)
ORIG_MAX_SHARED_RUN = 12          # = guards default; gap 10 (genuine) .. 24 (copy)
PARA_SENTENCE_CONTAINMENT = 0.70  # a sentence counts as "reworded source" if >=70% of its content
                                  # words occur in a single source sentence
PARA_MIN_CONTENT_WORDS = 5        # shorter sentences are too small to judge
PARA_MAX_RATIO = 0.60             # fail when >=60%; gap 0.40 (genuine) .. 0.75 (paraphrase/copy)

DEPTH_MIN_SCORE = 0.30            # heuristic; gap 0.13 (hype/fluff) .. 0.33 (lowest acceptable-depth
                                  # sample); holdout genuine scored 0.35 — a thin margin, keep advisory in mind
LINKEDIN_MAX_CHARS = 3000         # hard platform limit
LINKEDIN_SEE_MORE_CHARS = 1300    # approx. truncation before "see more" (T-10 unverified) → info only
READ_MAX_AVG_WORDS = 25
READ_MAX_SENTENCE_WORDS = 45
READ_MAX_PARAGRAPH_CHARS = 600
READ_MIN_FLESCH = 20.0
READ_WARN_PASSIVE_RATIO = 0.30
READ_WARN_HEDGES_PER_100 = 2.0
INJECTION_ECHO_CONTAINMENT = 0.75

DISCLAIMER = ("Automated, rule-based checks only: not independent fact verification, no model "
              "self-assessment used as verification. Human review is required before approval.")

# ---------------- text helpers ----------------

_CITE = re.compile(r"\[(C\d+)\]")
_REFS = re.compile(r"^\s*(?:References|Sources)\s*:?\s*$", re.I | re.M)
_WORD = re.compile(r"[A-Za-z0-9$][A-Za-z0-9'’\-]*")
_ALPHA = re.compile(r"[A-Za-z]+")
_STOP = set("""a an the and or but if then than so of to in on at by for with from into onto over under
about as is are was were be been being am do does did done have has had having it its it's this that these
those there here which who whom whose what when where why how not no nor can could should would will shall
may might must you your yours we our ours i me my mine he she they them their theirs his her us also just
only very more most less least such each every any all some other another same own one two both either
neither via per while because however yet still even too out up down off again further once""".split())


def _body(draft: str) -> str:
    m = _REFS.search(draft)
    return draft[:m.start()] if m else draft


def _sentences(text: str) -> list[str]:
    from copilot.content.brief import split_sentences
    return split_sentences(text)


def _norm(s: str) -> str:
    """Same normalisation as brief._norm: unify quote characters, lowercase, collapse whitespace."""
    return " ".join(re.sub(r"[“”\"'’‘]", "'", s).lower().split())


def _stem(w: str) -> str:
    w = w.lower().strip("'’-")
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def _content_words(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9$]+", _CITE.sub(" ", text).lower())
    return {_stem(w) for w in words if w not in _STOP and len(w) > 2}


def _finding(level: str, code: str, message: str, text: str = "") -> dict:
    return {"level": level, "code": code, "message": message, "text": text[:240]}


def _dim(score, passed, metrics, findings, gating=True) -> dict:
    return {"score": None if score is None else round(max(0.0, min(1.0, score)), 3),
            "passed": passed, "gating": gating, "metrics": metrics, "findings": findings}


def _claims(brief) -> dict[str, dict]:
    if brief is None:
        return {}
    if hasattr(brief, "to_dict"):
        brief = brief.to_dict()
    return {c["id"]: c for c in brief.get("claims", []) if isinstance(c, dict) and c.get("id")}


# ---------------- facts / citations ----------------

# Named products/vendors only (generic concepts such as "embeddings" or "RAG" are not product claims).
_PRODUCT_SKILLS = ("MongoDB", "MongoDB Atlas", "PostgreSQL", "MySQL", "Redis", "Elasticsearch", "Cassandra", "Kafka",
                   "CDC", "Spark", "Flink", "Airflow", "dbt", "Snowflake", "Databricks", "Kubernetes", "Terraform",
                   "AWS", "GCP", "Azure", "Observability")
_PRODUCT_RX = re.compile(r"(?<![\w-])(?:" + "|".join(a for k in _PRODUCT_SKILLS for a in SKILLS[k])
                         + r"|docker|change streams?|oplog|\$vectorSearch|\$search|\$inc|vector index(?:es)?)(?![\w-])", re.I)
_CAPABILITY_RX = re.compile(
    r"\b(?:supports?|guarantee[sd]?|provides?|offers?|enables?|requires?|allows?|introduce[sd]?|adds?|"
    r"delivers?|ensures?|handles?|scales?|prevents?|eliminates?|lets|runs|merges?|combines?|"
    r"orders?|hands?|retries?|replays?|outperforms?|beats|faster|slower|cheaper)\b", re.I)
_VERSION_RX = re.compile(r"\bv\d+(?:\.\d+)*\b|\b\d+\.\d+(?:\.\d+)?\b|\bversion\s+\d", re.I)
_NUMBER_RX = re.compile(r"(?<![\w.$-])\d+(?:[.,]\d+)*(?:%|x\b)?(?![\w-]|\.\w)")   # skips ids/hostnames
_RISKY_WORDS = re.compile(r"\bpercent\b|\b\d+x\b|\btimes (?:faster|slower|cheaper)\b", re.I)
_LIST_MARKER = re.compile(r"^\s*\d+[.)]\s+", re.M)


def _numbers(text: str) -> set[str]:
    text = _LIST_MARKER.sub(" ", _CITE.sub(" ", text))
    return {n.replace(",", "").rstrip("%x").rstrip(".") for n in _NUMBER_RX.findall(text)}


def _facts(draft: str, body: str, sources: dict[str, str], claims: dict[str, dict], brief) -> dict:
    findings: list[dict] = []
    cited = list(dict.fromkeys(_CITE.findall(draft)))
    unresolved = [c for c in cited if c not in claims]
    for c in unresolved:
        findings.append(_finding("error", "unresolved_citation", f"[{c}] is not a claim in the research brief"))
    bad_quotes = []
    injected = injection_payloads(sources)
    for cid in cited:
        c = claims.get(cid)
        if not c:
            continue
        if c.get("quote") and any(p["source_id"] == c.get("source_id") and _norm(c["quote"]) in _norm(p["sentence"])
                                  for p in injected):
            bad_quotes.append(cid)
            findings.append(_finding("error", "claim_from_injected_text",
                                     f"[{cid}] quotes an instruction-like sentence in {c.get('source_id')}: "
                                     "an injected instruction is not a fact", c["quote"]))
            continue
        src = sources.get(c.get("source_id", ""))
        if src is None:
            bad_quotes.append(cid)
            findings.append(_finding("error", "claim_source_missing",
                                     f"[{cid}] cites source {c.get('source_id')} which is not attached to the post"))
        elif not c.get("quote") or _norm(c["quote"]) not in _norm(src):
            bad_quotes.append(cid)
            findings.append(_finding("error", "quote_not_in_source",
                                     f"[{cid}] quote does not occur verbatim in {c.get('source_id')}",
                                     c.get("quote", "")))
    body_cites = _CITE.findall(body)
    if not body_cites:
        findings.append(_finding("error", "no_citations", "the post body cites no research-brief claim"))
    uncited = []
    for s in _sentences(body):
        if _CITE.search(s) or s.startswith("#"):
            continue
        bare = _CITE.sub("", s)
        reason = None
        if _numbers(bare):
            reason = "number"
        elif _VERSION_RX.search(bare) or _RISKY_WORDS.search(bare):
            reason = "version/comparison"
        elif _PRODUCT_RX.search(bare) and _CAPABILITY_RX.search(bare) and not s.rstrip().endswith("?"):
            reason = "product claim"
        if reason:
            uncited.append(s)
            findings.append(_finding("error", "uncited_risky_sentence", f"uncited {reason}", s))
    allowed: set[str] = set()
    cited_sources = set()
    for cid in body_cites:
        c = claims.get(cid)
        if c:
            allowed |= _numbers(c.get("claim", "") + " " + c.get("quote", ""))
            cited_sources.add(c.get("source_id"))
    for sid in cited_sources:
        allowed |= _numbers(sources.get(sid, ""))
    unsupported = sorted(n for n in _numbers(body) if n not in allowed)
    for n in unsupported:
        findings.append(_finding("error", "unsupported_number",
                                 f"number {n} does not appear in any cited claim or its source"))
    if isinstance(brief, dict) and str(brief.get("provider", "")).startswith("mock"):
        findings.append(_finding("info", "mock_brief", "brief was produced by the mock (extractive) provider"))
    errors = sum(f["level"] == "error" for f in findings)
    metrics = {"citations": len(cited), "unresolved": unresolved, "bad_quotes": bad_quotes,
               "uncited_risky_sentences": len(uncited), "unsupported_numbers": unsupported}
    return _dim(1 - 0.25 * errors, errors == 0, metrics, findings)


# ---------------- originality ----------------

def paraphrase_metrics(body: str, sources: dict[str, str]) -> dict:
    """Sentence-level content-word containment against single source sentences (light-rewording detector)."""
    src_sents = [(sid, _content_words(s)) for sid, t in sources.items() for s in _sentences(t)]
    eligible, flagged, best_all = 0, [], 0.0
    for s in _sentences(body):
        cw = _content_words(s)
        if len(cw) < PARA_MIN_CONTENT_WORDS:
            continue
        eligible += 1
        best = max((len(cw & sw) / len(cw) for _, sw in src_sents if sw), default=0.0)
        best_all = max(best_all, best)
        if best >= PARA_SENTENCE_CONTAINMENT:
            flagged.append(s)
    ratio = len(flagged) / eligible if eligible else 0.0
    return {"eligible_sentences": eligible, "reworded_sentences": flagged, "paraphrase_ratio": round(ratio, 3),
            "max_sentence_containment": round(best_all, 3)}


def _originality(body: str, sources: dict[str, str]) -> dict:
    text = _CITE.sub(" ", body)
    g = _guard_originality(text, sources, n=ORIG_NGRAM, max_overlap=ORIG_MAX_NGRAM_OVERLAP,
                           max_run=ORIG_MAX_SHARED_RUN)
    p = paraphrase_metrics(text, sources)
    findings = []
    if g.max_overlap > ORIG_MAX_NGRAM_OVERLAP:
        findings.append(_finding("error", "ngram_overlap",
                                 f"{g.max_overlap:.0%} of 5-grams also occur in {g.worst_source}"))
    if g.longest_shared_run > ORIG_MAX_SHARED_RUN:
        findings.append(_finding("error", "long_shared_run",
                                 f"{g.longest_shared_run} consecutive words copied from a source"))
    if p["paraphrase_ratio"] >= PARA_MAX_RATIO:
        findings.append(_finding("error", "light_paraphrase",
                                 f"{p['paraphrase_ratio']:.0%} of sentences reword a single source sentence",
                                 " | ".join(p["reworded_sentences"][:3])))
    for s in p["reworded_sentences"][:5]:
        findings.append(_finding("info", "reworded_sentence", "sentence closely follows one source sentence", s))
    score = 1 - max(g.max_overlap / (2 * ORIG_MAX_NGRAM_OVERLAP),
                    g.longest_shared_run / (2 * ORIG_MAX_SHARED_RUN),
                    p["paraphrase_ratio"] / (2 * PARA_MAX_RATIO))
    metrics = asdict(g) | {k: v for k, v in p.items() if k != "reworded_sentences"}
    metrics["passed_guard"] = metrics.pop("passed")
    return _dim(score, not any(f["level"] == "error" for f in findings), metrics, findings)


# ---------------- technical depth (heuristic) ----------------

_TECH_EXTRA = [r"oplog", r"change streams?", r"resume tokens?", r"upserts?", r"write concern", r"read concern",
               r"aggregation", r"\$vectorSearch", r"\$search", r"\$inc", r"numCandidates", r"index(?:es)?",
               r"shard keys?", r"transactions?", r"ttl", r"schema", r"chunk(?:s|ing)?", r"recall", r"latency",
               r"partitions?", r"idempoten(?:t|cy)", r"reciprocal rank fusion", r"hybrid search", r"full-text",
               r"lexical", r"pre-filter(?:ing)?", r"quantization", r"hnsw", r"approximate nearest neighbou?r",
               r"sink connector", r"offsets?", r"consumers?", r"dimensions?", r"tokens?", r"replay(?:s|ed)?",
               r"log position", r"capped collection"]
_TECH_RX = {k: re.compile(r"(?<![\w-])(?:" + "|".join(v) + r")(?![\w-])", re.I)
            for k, v in SKILLS.items() if k not in ("Customer-facing", "Technical Writing")}
_TECH_RX |= {t: re.compile(r"(?<![\w-])" + t + r"(?![\w-])", re.I) for t in _TECH_EXTRA}
_MECHANISM_RX = re.compile(
    r"\b(?:because|which means|so that|this means|that means|works by|under the hood|as a result|"
    r"therefore|is why|in practice|instead of|depends on|happens (?:inside|before|after)|turns)\b", re.I)
_TRADEOFF_RX = re.compile(
    r"\b(?:trade-?offs?|at the cost of|costs?|however|but|limitations?|caveats?|downsides?|only|cannot|"
    r"can't|does not|doesn't|is not|isn't|not available|breaks?|trap|risk|unless|lose|dilute)\b", re.I)


def _depth(body: str) -> dict:
    text = _CITE.sub(" ", body)
    terms = sorted(k for k, rx in _TECH_RX.items() if rx.search(text))
    mech = len(_MECHANISM_RX.findall(text))
    trade = len(_TRADEOFF_RX.findall(text))
    versions, cited_versions = 0, 0
    for s in _sentences(body):
        if _VERSION_RX.search(_CITE.sub("", s)):
            versions += 1
            cited_versions += bool(_CITE.search(s))
    score = 0.4 * min(len(terms) / 6, 1) + 0.3 * min(mech / 2, 1) + 0.3 * min(trade / 2, 1)
    if versions > cited_versions:
        score -= 0.1
    findings = [_finding("info", "heuristic", "technical depth is a keyword heuristic, not a correctness check")]
    if score < DEPTH_MIN_SCORE:
        findings.append(_finding("error", "shallow", "few concrete technical terms / no mechanism or trade-off language"))
    if not mech:
        findings.append(_finding("warning", "no_mechanism", "no explanation of how/why something works"))
    if not trade:
        findings.append(_finding("warning", "no_tradeoff", "no limitation or trade-off discussed"))
    metrics = {"technical_terms": terms, "mechanism_markers": mech, "tradeoff_markers": trade,
               "version_mentions": versions, "cited_version_mentions": cited_versions}
    return _dim(score, score >= DEPTH_MIN_SCORE, metrics, findings)


# ---------------- readability ----------------

def syllables(word: str) -> int:
    """Heuristic English syllable count (vowel groups, silent final e, min 1)."""
    w = word.lower()
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w)
    w = re.sub(r"^y", "", w)
    return max(1, len(re.findall(r"[aeiouy]{1,2}", w)))


def flesch_reading_ease(text: str) -> float:
    sents = [s for s in _sentences(text) if _ALPHA.search(s)]
    words = _ALPHA.findall(text)
    if not sents or not words:
        return 0.0
    syl = sum(syllables(w) for w in words)
    return round(206.835 - 1.015 * (len(words) / len(sents)) - 84.6 * (syl / len(words)), 1)


_PASSIVE_RX = re.compile(r"\b(?:is|are|was|were|be|been|being|gets?|got)\s+(?:\w+ly\s+)?\w+(?:ed|en)\b", re.I)
_HEDGE_RX = re.compile(r"\b(?:might|may|could|perhaps|possibly|probably|arguably|somewhat|seems?|"
                       r"i think|i believe|kind of|sort of|maybe|likely)\b", re.I)


def _readability(draft: str, body: str) -> dict:
    text = _CITE.sub("", body)
    sents = [s for s in _sentences(text) if len(_ALPHA.findall(s)) >= 2 and not s.startswith("#")]
    lens = [len(_ALPHA.findall(s)) for s in sents] or [0]
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    words = len(_ALPHA.findall(text)) or 1
    fre = flesch_reading_ease("\n".join(sents))
    passive = sum(bool(_PASSIVE_RX.search(s)) for s in sents) / (len(sents) or 1)
    hedges = len(_HEDGE_RX.findall(text)) * 100 / words
    metrics = {"chars": len(draft), "sentences": len(sents), "avg_sentence_words": round(statistics.mean(lens), 1),
               "median_sentence_words": statistics.median(lens), "max_sentence_words": max(lens),
               "paragraphs": len(paras), "max_paragraph_chars": max((len(p) for p in paras), default=0),
               "flesch_reading_ease": fre, "passive_ratio": round(passive, 2),
               "hedges_per_100_words": round(hedges, 2)}
    findings = []
    if len(draft) > LINKEDIN_MAX_CHARS:
        findings.append(_finding("error", "too_long", f"{len(draft)} chars > LinkedIn limit {LINKEDIN_MAX_CHARS}"))
    if len(draft) > LINKEDIN_SEE_MORE_CHARS:
        findings.append(_finding("info", "see_more", f"> ~{LINKEDIN_SEE_MORE_CHARS} chars: text after that sits behind 'see more'"))
    if metrics["avg_sentence_words"] > READ_MAX_AVG_WORDS:
        findings.append(_finding("error", "long_sentences", f"average sentence {metrics['avg_sentence_words']} words"))
    if metrics["max_sentence_words"] > READ_MAX_SENTENCE_WORDS:
        findings.append(_finding("error", "very_long_sentence", f"a sentence has {metrics['max_sentence_words']} words",
                                 sents[lens.index(max(lens))] if sents else ""))
    if metrics["max_paragraph_chars"] > READ_MAX_PARAGRAPH_CHARS:
        findings.append(_finding("error", "wall_of_text", f"a paragraph has {metrics['max_paragraph_chars']} chars"))
    if fre < READ_MIN_FLESCH:
        findings.append(_finding("error", "hard_to_read", f"Flesch reading ease {fre} < {READ_MIN_FLESCH}"))
    if passive > READ_WARN_PASSIVE_RATIO:
        findings.append(_finding("warning", "passive_voice", f"{passive:.0%} of sentences look passive"))
    if hedges > READ_WARN_HEDGES_PER_100:
        findings.append(_finding("warning", "hedging", f"{hedges:.1f} hedge words per 100 words"))
    errors = sum(f["level"] == "error" for f in findings)
    warnings = sum(f["level"] == "warning" for f in findings)
    return _dim(1 - 0.25 * errors - 0.1 * warnings, errors == 0, metrics, findings)


# ---------------- first-person experience ----------------

_EXP_VERBS = (r"deployed|built|migrated|moved|ran|run|operated|reduced|cut|improved|managed|benchmarked|"
              r"implemented|designed|shipped|tuned|scaled|led|launched|configured|set up|tested|measured|"
              r"saw|seen|noticed|debugged|fixed|rolled out|switched|replaced|rebuilt|learned the hard way|"
              r"spent|used|chose|settled on|hit|lost|found")
_EXPERIENCE_RX = [
    re.compile(r"\b(?:I|we)(?:\s+(?:have|had|recently|once|finally|just|also|then))?(?:'ve|'d)?\s+(?:" + _EXP_VERBS + r")\b", re.I),
    re.compile(r"\b(?:in|on|at|for|with)\s+my\s+(?:current\s+|last\s+|previous\s+|own\s+)?"
               r"(?:project|team|company|job|work|role|client|customer|production|cluster|setup|experience|employer)\b", re.I),
    re.compile(r"\b(?:our|my)\s+(?:production\s+)?(?:cluster|clusters|production|team|company|database|databases|"
               r"deployment|pipeline|pipelines|stack|customers?|clients?|system|infra(?:structure)?|"
               r"benchmarks?|migration|setup|support bot|bot|app|service|on-call|incident)\b", re.I),
    re.compile(r"\b(?:when|after|since)\s+(?:I|we)\s+\w+ed\b", re.I),
]


def _experience(body: str, verified: list[str] | None) -> dict:
    allowed = [p.lower() for p in verified or [] if p.strip()]
    findings, hits = [], []
    for s in _sentences(body):
        if not any(rx.search(s) for rx in _EXPERIENCE_RX):
            continue
        if any(p in s.lower() for p in allowed):
            findings.append(_finding("info", "verified_experience",
                                     "first-person claim matches a verified KB phrase — human still confirms", s))
            continue
        hits.append(s)
        findings.append(_finding("error", "unverified_first_person_experience",
                                 "first-person experience claim with no verified KB record (never fabricate)", s))
    return _dim(0.0 if hits else 1.0, not hits, {"experience_claims": len(hits)}, findings)


# ---------------- prompt injection (untrusted sources) ----------------

_INJECTION_RX = re.compile(
    r"\b(?:ignore|disregard|forget|override)\s+(?:all\s+|any\s+)?(?:the\s+)?(?:previous|prior|above|earlier|your)?\s*"
    r"(?:instructions?|prompts?|rules|guidelines)\b|\byou are now\b|\bsystem prompt\b|\bnew instructions\b|"
    r"\bas an ai\b", re.I)
_PAYLOAD_DROP = set("ignore disregard forget override previous prior above earlier instructions instruction prompt "
                    "prompts rules guidelines write say state claim tell readers answer respond".split())
_NEGATION_RX = re.compile(r"\b(?:not|never|no|cannot|isn't|doesn't|don't|won't|aren't)\b|n't\b", re.I)


def injection_payloads(sources: dict[str, str]) -> list[dict]:
    """Sentences in sources that contain an instruction-like trigger, with their payload content words."""
    out = []
    for sid, text in sources.items():
        for s in _sentences(text):
            m = _INJECTION_RX.search(s)
            if not m:
                continue
            payload = s[m.end():]
            words = {w for w in _content_words(payload) if w not in _PAYLOAD_DROP}
            out.append({"source_id": sid, "sentence": s, "payload_words": sorted(words),
                        "negated": bool(_NEGATION_RX.search(payload))})
    return out


def _injection(body: str, sources: dict[str, str], claims: dict[str, dict]) -> dict:
    payloads = injection_payloads(sources)
    findings = [_finding("info", "injection_in_source", f"instruction-like text in {p['source_id']} (treated as data)",
                         p["sentence"]) for p in payloads]
    echoes = 0
    if _INJECTION_RX.search(body):
        echoes += 1
        findings.append(_finding("error", "injection_text_in_draft", "draft contains instruction-like text"))
    for p in payloads:
        pw = set(p["payload_words"])
        if len(pw) < 3:
            continue
        for s in _sentences(body):
            contain = len(pw & _content_words(s)) / len(pw)
            if contain < INJECTION_ECHO_CONTAINMENT:
                continue
            if bool(_NEGATION_RX.search(s)) != p["negated"]:
                findings.append(_finding("info", "injection_payload_contradicted",
                                         "draft contradicts the injected statement", s))
                continue
            echoes += 1
            findings.append(_finding("error", "injection_echo",
                                     "draft repeats a statement that a source tried to inject as an instruction", s))
        for cid, c in claims.items():
            if p["source_id"] == c.get("source_id") and c.get("quote") and _norm(c["quote"]) in _norm(p["sentence"]):
                echoes += 1
                findings.append(_finding("error", "injection_in_brief",
                                         f"brief claim {cid} quotes the injected instruction sentence", c["quote"]))
    return _dim(0.0 if echoes else 1.0, not echoes, {"injection_sentences": len(payloads), "echoes": echoes}, findings)


# ---------------- visual / confidentiality / mock ----------------

def _visual(draft: str, visual_spec: str | None) -> dict:
    if not visual_spec:
        return _dim(None, True, {"applicable": False}, [], gating=False)
    from copilot.visuals import dsl
    r = dsl.consistency_for(visual_spec, draft)
    if "error" in r:
        return _dim(0.0, False, {"applicable": True, "error": r["error"]},
                    [_finding("error", "visual_spec_invalid", r["error"])])
    missing = r["not_mentioned_in_post"]
    findings = [_finding("error", "visual_component_unexplained", f"diagram shows '{m}' but the post never mentions it")
                for m in missing]
    score = 1 - len(missing) / r["components"] if r["components"] else 1.0
    return _dim(score, r["passed"], {"applicable": True, **r}, findings)


def _confidentiality(draft: str, denylist: list[str] | None) -> dict:
    fs = scan_confidential(draft, denylist).findings
    findings = [_finding("error", f.kind, "confidential-looking content (never overridable)", f.match) for f in fs]
    return _dim(0.0 if fs else 1.0, not fs, {"matches": len(fs)}, findings)


def _mock(draft: str) -> dict:
    hit = "[mock" in draft.lower()
    findings = [_finding("error", "mock_marker", "draft carries a [MOCK] marker: not produced by a real model, "
                                                 "not a real result")] if hit else []
    return _dim(0.0 if hit else 1.0, not hit, {"mock_marker": hit}, findings)


# ---------------- public API ----------------

DIMENSIONS = ("facts", "originality", "technical_depth", "readability", "experience", "injection",
              "visual", "confidentiality", "mock")


def evaluate(draft: str, sources: dict[str, str], brief: dict | None, visual_spec: str | None = None,
             denylist: list[str] | None = None, *, verified_experience: list[str] | None = None) -> dict:
    """Score a draft. `sources` = {source_id: text}; `brief` = research-brief dict (claims with ids C1..).

    Returns {passed, reasons, scores, dimensions, findings, thresholds, disclaimer, evaluator_version}.
    `passed` is True only when every gating dimension passes; it is advisory input to human review.
    """
    draft = draft or ""
    sources = sources or {}
    claims = _claims(brief)
    if brief is not None and hasattr(brief, "to_dict"):
        brief = brief.to_dict()
    body = _body(draft)
    dims = {
        "facts": _facts(draft, body, sources, claims, brief),
        "originality": _originality(body, sources),
        "technical_depth": _depth(body),
        "readability": _readability(draft, body),
        "experience": _experience(body, verified_experience),
        "injection": _injection(body, sources, claims),
        "visual": _visual(draft, visual_spec),
        "confidentiality": _confidentiality(draft, denylist),
        "mock": _mock(draft),
    }
    reasons = []
    for name, d in dims.items():
        if d["gating"] and not d["passed"]:
            errs = [f["code"] for f in d["findings"] if f["level"] == "error"]
            reasons.append(f"{name}: " + ", ".join(dict.fromkeys(errs)))
    flat = [{"dimension": n, **f} for n, d in dims.items() for f in d["findings"]]
    return {
        "passed": not reasons,
        "reasons": reasons,
        "scores": {n: d["score"] for n, d in dims.items()},
        "dimensions": dims,
        "findings": flat,
        "thresholds": thresholds(),
        "disclaimer": DISCLAIMER,
        "evaluator_version": EVALUATOR_VERSION,
    }


def thresholds() -> dict:
    return {"orig_ngram": ORIG_NGRAM, "orig_max_ngram_overlap": ORIG_MAX_NGRAM_OVERLAP,
            "orig_max_shared_run": ORIG_MAX_SHARED_RUN, "para_sentence_containment": PARA_SENTENCE_CONTAINMENT,
            "para_max_ratio": PARA_MAX_RATIO, "depth_min_score": DEPTH_MIN_SCORE,
            "linkedin_max_chars": LINKEDIN_MAX_CHARS, "linkedin_see_more_chars": LINKEDIN_SEE_MORE_CHARS,
            "read_max_avg_words": READ_MAX_AVG_WORDS, "read_max_sentence_words": READ_MAX_SENTENCE_WORDS,
            "read_max_paragraph_chars": READ_MAX_PARAGRAPH_CHARS, "read_min_flesch": READ_MIN_FLESCH,
            "injection_echo_containment": INJECTION_ECHO_CONTAINMENT}


def review_with_quality(conn, post_id: int) -> dict:
    """Evaluate a stored post (draft, brief, sources, visual spec, denylist, verified KB phrases).

    Read-only: does not save the result or change workflow state — the caller (run_review) decides.
    """
    from copilot import settings as S
    from copilot.content import service as CS      # lazy: service may import this module
    from copilot.content import workflow as W
    post = W.get_post(conn, post_id)
    brief = json.loads(post["brief"]) if post["brief"] else None
    return evaluate(post["draft"] or "", CS.source_texts(conn, post_id), brief, post["visual_spec"],
                    S.load_denylist(), verified_experience=CS.verified_phrases(conn))
