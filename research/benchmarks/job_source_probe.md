# Job Source Probe Results (2026-12-06)

Real HTTP probes, not mock results. Client: Python 3.13 `urllib`, sequential, 0.7–1.2 s between requests, `User-Agent: personal-job-research/0.1`, run from a single machine in Taiwan. Latency is a single sample (wall-clock including TLS), so treat it as an order of magnitude, not a benchmark. All payloads are public job postings.

Evidence files (trimmed, at most 5 jobs each, descriptions truncated): `research/evidence/job_sources/`. Full fixtures for the PoC (2 complete jobs each): `tests/fixtures/jobs_{greenhouse,lever,ashby}_sample.json`.

## 1. Full board fetch with content (ATS)

| ATS | Company (token) | Endpoint | HTTP | Total jobs | Target-role title matches* | Bytes | Latency |
|---|---|---|---|---|---|---|---|
| Greenhouse | MongoDB (`mongodb`) | `boards-api.greenhouse.io/v1/boards/mongodb/jobs?content=true` | 200 | 432 | 64 | 5.0 MB | 548 ms |
| Greenhouse | Datadog (`datadog`) | same pattern | 200 | 392 | 17 | 4.9 MB | 545 ms |
| Greenhouse | Elastic (`elastic`) | same pattern | 200 | 366 | 48 | 7.3 MB | 842 ms |
| Lever | Palantir (`palantir`) | `api.lever.co/v0/postings/palantir?mode=json` | 200 | 302 | 13 | 5.9 MB | 2249 ms |
| Lever | Spotify (`spotify`) | same pattern | 200 | 110 | 1 | 1.0 MB | 1487 ms |
| Ashby | Snowflake (`snowflake`) | `api.ashbyhq.com/posting-api/job-board/snowflake?includeCompensation=true` | 200 | 399 | 87 | 5.2 MB | 650 ms |
| Ashby | ClickHouse (`clickhouse`) | same pattern | 200 | 215 | 36 | 3.0 MB | 426 ms |
| Ashby | Redis (`redis`) | same pattern | 200 | 28 | 2 | 0.4 MB | 296 ms |

*Target-role regex on the title: `data engineer|database|dba|mongodb|technical support|support engineer|solutions? (engineer|architect)|customer success engineer|technical account|genai|ai engineer|kafka|reliability` (case-insensitive). It's a rough count, not a match score.

Single-job detail endpoint:

| ATS | Request | HTTP | Latency | Finding |
|---|---|---|---|---|
| Greenhouse | `/v1/boards/mongodb/jobs/8359903?pay_transparency=true&questions=false` | 200 | 302 ms | Adds `pay_input_ranges`: `[{min_cents: 11800000, max_cents: 23100000, currency_type: "USD", title, blurb}]`. The list endpoint does **not** return this field. |

## 2. Response fields actually observed

**Greenhouse** list (`?content=true`). Top level: `jobs`, `meta`. Per job: `absolute_url, ai_disclaimer, ai_opt_out_request_url, application_deadline, company_name, content (HTML-entity-escaped HTML), data_compliance, departments, education (some boards), first_published, id, include_ai_disclaimer, internal_job_id, language, location{name}, metadata[] (company-defined, e.g. MongoDB "Region", Elastic "Target Remote Countries"), offices, requisition_id, title, updated_at`. There's **no** structured remote flag and **no** salary in the list response.

**Lever** (`mode=json`). It returns a top-level array. Per job: `additional, additionalPlain, applyUrl, categories{commitment, department, location, team, allLocations[]}, country (ISO2), createdAt (epoch ms), description, descriptionPlain, descriptionBody, descriptionBodyPlain, hostedUrl, id, lists[{text, content}], opening, openingPlain, salaryRange (only some postings, seen on Spotify's board), text (= title), workplaceType (hybrid/remote/onsite)`.

**Ashby** (`includeCompensation=true`). Top level: `apiVersion, jobs`. Per job: `address, applyUrl, compensation{compensationTierSummary, scrapeableCompensationSalarySummary, compensationTiers[], summaryComponents[]}, department, descriptionHtml, descriptionPlain, employmentType, id, isListed, isRemote, jobUrl, location, publishedAt, secondaryLocations[], shouldDisplayCompensationOnJobPostings, team, title, workplaceType`.
- Snowflake fills in compensation (for example `"$160K – $230K"` and `"A$117K – A$167.9K"`). ClickHouse and Redis return empty compensation objects. Disclosure depends on the employer and the jurisdiction.
- ClickHouse lists the same title, `QA Engineer - Core Database (remote)`, at least 5 times (one per location/requisition). Dedup is required within a single source, not just across sources.

## 3. Token discovery (lightweight list call, no content)

There were 97 discovery requests across Greenhouse, Lever and Ashby, plus 28 name-check requests. A token was accepted only on HTTP 200 **with jobs > 0**. Ashby and Greenhouse return 404 for unknown boards. **SmartRecruiters returns 200 with `totalFound: 0` for unknown companies** (seen with `Visa`), so an empty result there can't prove the token exists.

Name-collision check: Greenhouse `GET /v1/boards/{token}` returns the board `name`. `wise` resolved to "Wise Worksite Field Sales", which is a different company, so it was rejected. For Ashby, the check was whether the company name appears in `descriptionPlain`: all 13 checked boards passed.

Boards that exist but have 0 jobs (treat as stale or not in use): Ashby `confluent`, Greenhouse `mercari`.

Not found (404) on the guessed tokens: Couchbase (`couchbase` on GH/Lever/Ashby; the real token is `couchbaseinc`), Aiven, dbt Labs, Qdrant, Mistral AI, Hugging Face (Ashby; it's on Workable), Grab, Atlassian, Canva, Shopify, HashiCorp, Redpanda (GH; it's on Ashby as `redpanda-data`), Personio (GH), Signavio, Temporal (GH; it's on Ashby).

Latency ranges in discovery: Greenhouse 160–810 ms, Ashby 250–1300 ms, Lever 600–7350 ms (Lever 404s were slow).

The verified tokens are in `examples/companies.example.yaml`.

## 4. Other ATS public feeds

| ATS | Request | HTTP | Latency | Result |
|---|---|---|---|---|
| SmartRecruiters | `api.smartrecruiters.com/v1/companies/BoschGroup/postings?limit=2` | 200 | 325 ms | `totalFound: 5130`. Location has `remote`/`hybrid` booleans. |
| SmartRecruiters | `.../BoschGroup/postings?limit=3&q=data%20engineer` | 200 | 423 ms | `totalFound: 2388`. The `q` filter works, but it's loose. |
| SmartRecruiters | `.../Visa/postings?limit=2` | 200 | 1155 ms | `totalFound: 0`, which is ambiguous (see above). |
| Workable | `apply.workable.com/api/v1/widget/accounts/huggingface` | 200 | 1042 ms | 9 jobs, `telecommuting` flag. |
| Workable | `www.workable.com/api/accounts/huggingface?details=true` | 200 | 331 ms | 9 jobs with `description`, `experience`, `function`, `locations`. |
| Personio | `personio.jobs.personio.de/xml` | 200 | 1668 ms | XML `<workzag-jobs><position>`: `seniority`, `yearsOfExperience`, `schedule`, `office`. Contained a test posting (`[Sharin - Test]`). |
| Recruitee | `bunq.recruitee.com/api/offers/` | 200 | 3483 ms | 16 offers, 447 KB. Has structured `salary{min,max,period,currency}`, `remote/hybrid/on_site`, `experience_code`. |
| Teamtailor | not probed | — | — | Public API requires a company-issued key. UNVERIFIED. |
| Workday | **deliberately not probed** | — | — | The `/wday/cxs/` endpoints are undocumented. See the ToS assessment. |

## 5. Aggregators

| Source | Request | HTTP | Latency | Total | Notes |
|---|---|---|---|---|---|
| Remotive | `remotive.com/api/remote-jobs?category=software-dev&search=data%20engineer&limit=5` | 200 | 647 ms | 15 | Legal notice in the payload: link back, no resubmission to third-party sites, jobs delayed 24 h. Search is loose (top hit was a copywriter role). |
| RemoteOK | `remoteok.com/api?tag=database` | 200 | 1120 ms | 0 | The response held only the legal notice object (link back with a followed link). It returned 0 jobs for this tag, cause unknown. PARTIALLY VERIFIED. |
| We Work Remotely | `weworkremotely.com/categories/remote-back-end-programming-jobs.rss` | 200 | 896 ms | 33 items | RSS 2.0 with custom `<region>`, `<country>`, `<skills>`, `<category>`. `ttl` 60. |
| Himalayas | `himalayas.app/jobs/api?limit=5` | 200 | 312 ms | 122,681 | Cursor pagination (`nextCursor`; offset is deprecated). Structured `minSalary/maxSalary/currency`, `seniority`, `locationRestrictions`, `timezoneRestrictions`. |
| Arbeitnow | `www.arbeitnow.com/api/job-board-api` | 200 | 517 ms | 300/page | Terms in the payload: free, don't abuse, contact for commercial use. Updated hourly. Mostly Germany/EU. |
| Jobicy | `jobicy.com/api/v2/remote-jobs?count=5&tag=data%20engineer` | 200 | 1029 ms | 5 | Legacy endpoint notice ("migrate to `jobicy.com/api/jobs`"). Requires credit and link, with apply buttons going to the original URL. Has `salaryMin/Max`, `jobLevel`, `jobGeo`. |
| HN Algolia | `hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring&hitsPerPage=5` | 200 | 425 ms | 516 | Latest: "Ask HN: Who is hiring? (December 2026)", id 50716606, 281 comments. |
| HN Algolia | `hn.algolia.com/api/v1/search?tags=comment,story_50716606&query=MongoDB&hitsPerPage=3` | 200 | 385 ms | — | Comment-level keyword search inside a thread works. Each comment is free text (`Company \| Role \| Location \| ...`). |

## 6. Company intelligence / sponsor sources

| Source | Request | HTTP | Latency | Result |
|---|---|---|---|---|
| SEC EDGAR | `data.sec.gov/submissions/CIK0001441816.json` | 200 | 865 ms | `MongoDB, Inc.`, recent forms `4, 144, 10-Q, 8-K, 144`. A generic UA was accepted here. `www.sec.gov` pages returned **403 "Request Rate Threshold Exceeded"** to the same generic UA. The SEC asks for a declared UA with contact info, which this project should not put in. See the doc. |
| GitHub | `api.github.com/orgs/mongodb` | 200 | 386 ms | 313 public repos. Unauthenticated limit `X-RateLimit-Limit: 60`/h. |
| Wikidata | `wikidata.org/w/api.php?action=wbsearchentities&search=MongoDB%20Inc.` | 200 | 674 ms | Q4546965 "MongoDB Inc." |
| UK sponsor register | `gov.uk/api/content/government/publications/register-of-licensed-sponsors-workers` | 200 | 905 ms | Updated 2026-12-04. Attachment CSV `SP_-_Worker_and_Temporary_Worker_Web_Register_-_2026-12-04.csv`, 10.9 MB, `text/csv`. The filename and media id change with each update, so resolve it through the Content API. |
| NL IND recognised sponsors | `ind.nl/en/public-register-recognised-sponsors/public-register-regular-labour-and-highly-skilled-migrants` | 200 (curl/Schannel) | 3574 ms | An HTML table on the page (~13k `<tr>`, 976 KB) with no CSV link. It contains "MongoDB Netherlands B.V.". Python `urllib` failed with SSL CERTIFICATE_VERIFY_FAILED (local CA bundle issue; certifi/truststore needed). |
| US DOL OFLC performance data | `dol.gov/agencies/eta/foreign-labor/performance` | **403** | 125 ms | Blocked for both urllib and curl with a non-browser UA. The LCA disclosure files are UNVERIFIED in this session. |
| USCIS H-1B Employer Data Hub | `uscis.gov/tools/reports-and-studies/h-1b-employer-data-hub` | 200 | 1286 ms | Page reachable. Download format not verified. |
