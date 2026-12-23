# Product Requirements

## 1. Product Positioning

**AI Career Copilot** is a single-user personal career system for a Taiwan-based Senior Data Engineer / MongoDB DBA. It connects four activities into a continuous data cycle:

```
Verified experience (knowledge base) → Technical content (English LinkedIn articles) → Professional visibility
         ↑                                 ↑                                        │
         │                                 │ Job skill demand drives topics         ↓
 Learning outcomes ← Skill gaps ← Job discovery and explainable matching → Tailored applications → Interviews
```

It is not an automatic application bot, LinkedIn scraper, multi-user SaaS, or tool for writing fabricated experience.

## 2. Target User and Scenarios

| Scenario | Current Pain Point | Desired Outcome |
|---|---|---|
| Publish 1–3 substantive English technical articles per week | Research takes time; English writing and verification are costly; risk of errors or disclosure of work secrets | Traceable research brief → English draft → automated checks → publication after my approval |
| Find overseas jobs | Noisy LinkedIn search, unclear visa conditions, difficult comparison | Automatically retrieve target-company openings daily, with evidence-backed fit scores and visa status |
| Tailor a resume to each job | Slow manual editing and risk of overstating qualifications | Automatically rank/select verified experience only, with an authenticity report |
| Make better use of LinkedIn Premium | Unclear which features can be integrated | Distinguish manual-only features from equivalent capabilities that can be built |

## 3. Success Metrics (6 Months)

| Metric | Target | Measurement |
|---|---|---|
| Publishing cadence | ≥ 1 article/week for 12 consecutive weeks | `post.state='published'` |
| Production time per article | ≤ 90 minutes from topic selection to approval | `workflow_event` elapsed time |
| Verification quality | Zero published articles requiring technical corrections afterward; zero confidentiality incidents | Manual records |
| Job discovery | ≥ 10 jobs/week with scores ≥ 70 and no hard fail | `job_match` |
| Application efficiency | ≤ 30 minutes to prepare a package for one opening | `application_event` |
| Response rate | Track and compare monthly (no absolute target; describe only when samples are small) | `v_application_funnel` |

## 4. Functional Requirements (Summary; See FEATURE_MATRIX for Full List and Priorities)

**FR-A Content:** Topic recommendations with reasons, source management (allowlist/denylist, credibility, date), research brief (claim ↔ verbatim quotation), 13-stage generation, checks (citations/numbers/experience claims/confidentiality/originality), programmatic technical diagrams, human approval, official API publishing, and manual performance entry.
**FR-B Jobs:** Public ATS retrieval, normalization and deduplication, configurable search criteria, explainable scoring (rubric + evidence + unknowns), four-state visa/relocation status, and company research.
**FR-C Applications:** Master resume (evidence/verification/visibility), JD-based tailoring, DOCX/PDF, authenticity reports, cover letter and message drafts, application tracking, and proposed email categorization.
**FR-D Premium:** Plan settings (pending confirmation), feature classification matrix, manual forms, InMail quota ledger, and recipient prioritization.
**FR-E/F/G/H:** Learning plans, interview question bank and simulation, networking CRM, and career analytics dashboard.

## 5. Nonfunctional Requirements

| Category | Requirement |
|---|---|
| Platform | Native Windows, no WSL/Docker required; single-machine SQLite |
| Security | No confidential data in git or sent to external LLMs (technically enforced); encrypted tokens; audit all external LLM calls |
| Compliance | Official APIs/exports only; human approval for all external actions; no automated bulk interaction |
| Authenticity | Outputs may claim only verified experience; all technical claims are traceable to sources |
| Reliability | Idempotent external actions; human reconciliation for uncertain outcomes; daily backups |
| Replaceability | LLM/search/job sources/images each have provider interfaces and mocks |
| Testability | Core logic fully testable offline; CI requires no keys |
| Cost | Minimum plan ≈ US$0/month (excluding LinkedIn subscription); see COST_ANALYSIS for balanced plan |
| Language | Traditional Chinese interface; English outputs (optional Chinese reference translation) |

## 6. Explicit Exclusions

Unauthorized LinkedIn scraping or browser automation, Easy Apply bots, automated bulk applications, automated connection requests/messages/likes/comments, fabricated experience or benchmarks, hidden real-time interview cheating assistants, and multi-user account systems.
