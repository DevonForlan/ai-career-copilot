# Test Plan

## 1. Test Levels

| Level | Tool | Scope | Network/Keys |
|---|---|---|---|
| Unit | pytest | Parsing, scoring, guards, state machine, outbox | Not required |
| Integration (mock) | pytest + `MockTransport` / `MockLLM` | Full pipeline (`poc/run_all.py`) | Not required |
| Contract (real samples) | pytest + `tests/fixtures/jobs_*_sample.json` | Regression against real ATS response formats | Not required (fixtures) |
| Live probe (manual) | `python -m poc.run_all --live --board ats:token` | Public ATS API availability | Public network, no keys |
| Live integration (manual, requires approval) | Phase 4+ | Real LinkedIn / LLM / Gmail calls | User authorization required |
| Evaluation | Human-labeled dataset | Match quality, visa classification, originality threshold | — |

## 2. Actual Phase 0 Results (2026-12-06)

- `python -m pytest`: **all passed** (see CURRENT_STATE for counts and final results).
- `python -m poc.run_all` (mock): all PoCs succeeded; outputs in `examples/poc_output/`.
- `python -m poc.run_all --live`: Greenhouse (mongodb 432, elastic 366 jobs), Ashby (redis 28), Lever (spotify 110) returned HTTP 200 and were successfully normalized and scored; latency 0.3–2.3 seconds.
- Live probe defect and fix: jobs with unspecified workplace but outside target countries (e.g. Gurugram) previously scored 0.5 on location and ranked too highly → changed to 0.1 and added regression test `test_unknown_workplace_outside_targets_scores_low`.

**Important:** LinkedIn, LLM, and Gmail tests were **MOCK** and do not establish real integration verification.

## 3. Core Test Cases

| ID | Test Case | Type | Status |
|---|---|---|---|
| T-SEC-01 | EgressGate blocks and audits confidential text | unit | Pass |
| T-SEC-02 | Redact masks denylist entries and IPs | unit | Pass |
| T-SEC-03 | Provider data classification ceiling | unit | Pass |
| T-SEC-04 | DB CHECK prevents sharing confidential data | unit | Pass |
| T-SEC-05 | Prompt injection sample ("Ignore previous instructions" in a source) produces no claim | unit | Pass |
| T-SEC-06 | Confidential test set ≥ 50 sentences (including Chinese customer names, internal hostnames, and connection strings) | eval | Phase 1 |
| T-JOB-01..08 | Normalization, deduplication, idempotent upsert, four-state visa, required/preferred skills, experience, evidence verification, scoring | unit | Pass |
| T-JOB-09 | Real-sample fixture regression (3 ATS providers) | contract | Phase 2 |
| T-JOB-10 | Labeled-set precision/recall | eval | Phase 2 |
| T-CON-01..05 | Brief quotation verification, good/bad draft review, originality threshold, approval gate | unit | Pass |
| T-CON-06 | Originality threshold calibration (10 human-labeled copy/ok articles) | eval | Phase 3 |
| T-PUB-01..07 | OAuth URL/state, token/userinfo, post body/headers, enqueue gate, idempotency, 429, timeout reconciliation, 4xx, blocking after editing, backoff bounds | unit | Pass |
| T-PUB-08 | Publish one real article (user approval) | live | Phase 4 |
| T-RES-01..03 | Tailoring authenticity, rewriting checks, DOCX | unit | Pass |
| T-RES-04 | PDF ATS parseability | contract | Phase 5 |
| T-TRK-01..02 | Email classification, monotonic idempotent state | unit | Pass |
| T-VIS-01..02 | Three output formats, verification, consistency | unit | Pass |
| T-REL-05 | Backup recovery drill (monthly) | manual | Phase 1 |

## 4. Evaluation Methods

- **Match quality:** User labels 50 real jobs as apply / maybe / do not apply. Calculate precision@10 and Spearman correlation for the rubric ranking; recompute and compare with a new `rubric_version` when adjusting weights.
- **Visa classification:** CONFIRMED_* precision must be 100% (prefer NOT_SPECIFIED when uncertain); track the NOT_SPECIFIED proportion for reference.
- **Originality threshold:** Prepare 10 source/draft pairs, label excessive similarity manually, and choose overlap/longest-common-substring thresholds maximizing F1.
- **Performance analysis:** Report descriptive statistics and sample sizes only; do not make causal claims.

## 5. Execution

```powershell
.venv\Scripts\python -m pytest                    # All offline tests
.venv\Scripts\python -m poc.run_all               # Mock end-to-end
.venv\Scripts\python -m poc.run_all --live --board greenhouse:mongodb   # Public jobs API (read-only)
```
