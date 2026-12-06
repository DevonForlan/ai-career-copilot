# Sources — Job Discovery, Matching, Market & Company Intelligence

Format: URL | type | accessed | supports what. "probe" means a real HTTP call was made on that date. Status codes are recorded in `research/benchmarks/job_source_probe.md`.

## ATS public APIs
- https://developer.greenhouse.io/job-board.html | official docs | 2026-12-06 | GET endpoints keyless; only the POST application endpoint needs Basic Auth; "Requests may be rate limited"
- https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true | API (probe) | 2026-12-06 | 30 target boards return 200; job fields; no salary in the list response
- https://boards-api.greenhouse.io/v1/boards/mongodb/jobs/8359903?pay_transparency=true | API (probe) | 2026-12-06 | `pay_input_ranges` structured salary
- https://boards-api.greenhouse.io/v1/boards/{token} | API (probe) | 2026-12-06 | board `name` for collision check (`wise` ≠ Wise)
- https://github.com/lever/postings-api | official docs (README) | 2026-12-06 | `skip`/`limit`, EU instance, JSON/HTML/iframe modes
- https://api.lever.co/v0/postings/{site}?mode=json | API (probe) | 2026-12-06 | Palantir 302, Spotify 110; `workplaceType`, `country`, `salaryRange`
- https://developers.ashbyhq.com/docs/public-job-posting-api | official docs | 2026-12-06 | `includeCompensation`; intended for careers pages
- https://api.ashbyhq.com/posting-api/job-board/{name}?includeCompensation=true | API (probe) | 2026-12-06 | 16 target boards 200; `isRemote`, `compensation`; duplicate titles within a board
- https://developers.smartrecruiters.com/docs/posting-api | official docs | 2026-12-06 | Posting API exists; rate-limiting section (numbers not captured)
- https://api.smartrecruiters.com/v1/companies/{id}/postings | API (probe) | 2026-12-06 | BoschGroup 5130 postings; unknown company returns 200 with 0
- https://apply.workable.com/api/v1/widget/accounts/{sub} | public widget endpoint (probe) | 2026-12-06 | Hugging Face 9 jobs
- https://www.workable.com/api/accounts/{sub}?details=true | public endpoint (probe) | 2026-12-06 | descriptions included
- https://{company}.recruitee.com/api/offers/ | public endpoint (probe) | 2026-12-06 | structured salary, remote/hybrid flags
- https://{company}.jobs.personio.de/xml | public XML feed (probe) | 2026-12-06 | seniority, yearsOfExperience; contains test postings
- Workday `/wday/cxs/` | undocumented internal endpoint | not accessed (policy) | basis for the REJECT (automation) assessment

## Aggregators
- https://developer.adzuna.com/overview | official docs | 2026-12-06 | app_id/app_key registration required
- https://remotive.com/api/remote-jobs | API (probe) | 2026-12-06 | legal notice: link back, no resubmission to third parties, 24 h delay
- https://remotive.com/api-documentation (redirects to github.com/remotive-com/remote-jobs-api) | docs | 2026-12-06 | API docs location
- https://remoteok.com/api | API (probe) | 2026-12-06 | legal notice (dofollow backlink required); `tag=database` returned 0 jobs
- https://weworkremotely.com/categories/remote-back-end-programming-jobs.rss | RSS (probe) | 2026-12-06 | 33 items, custom region/country/skills tags
- https://himalayas.app/api | official docs | 2026-12-06 | no key required; free key gives 60 req/min, 10,000/day
- https://himalayas.app/jobs/api | API (probe) | 2026-12-06 | 122,681 jobs; cursor pagination; salary, timezone restrictions
- https://www.arbeitnow.com/api/job-board-api | API (probe) | 2026-12-06 | terms in payload: free, no abuse, commercial use needs contact; hourly updates
- https://jobicy.com/api/v2/remote-jobs | API (probe) | 2026-12-06 | legacy notice → `jobicy.com/api/jobs`; attribution required
- https://hn.algolia.com/api/v1/search_by_date?tags=story,author_whoishiring | API (probe) | 2026-12-06 | December 2026 thread id 50716606
- https://hn.algolia.com/api/v1/search?tags=comment,story_50716606&query=MongoDB | API (probe) | 2026-12-06 | in-thread comment search works
- https://developers.usajobs.gov/ | docs | 2026-12-06 | HTTP 400 to script UA; relevance assessed as none
- https://github.com/speedyapply/JobSpy | open-source repo (gh api) | 2026-12-06 | MIT; scrapes LinkedIn/Indeed/Glassdoor, so REJECT; `model.py` schema reference
- LinkedIn Job Posting API, Indeed Publisher API, Google Cloud Talent Solution | prior knowledge | not accessed | REJECT rationale (UNVERIFIED)

## Matching / taxonomy
- https://ec.europa.eu/esco/api/search | API (probe) | 2026-12-06 | "MongoDB" skill → 0 results; "NoSQL" → 2; occupations searchable
- https://esco.ec.europa.eu/en/about-esco/data-science-and-esco/esco-data-licence | licence page | 2026-12-06 | HTTP 404 (licence text not confirmed)
- https://www.onetcenter.org/license_db.html | licence page | 2026-12-06 | O*NET 31.0 database CC BY 4.0
- https://lightcast.io/open-skills/access | product page | 2026-12-06 | API access requires registration; licence details not captured
- https://github.com/srbhr/Resume-Matcher | open-source repo (gh api) | 2026-12-06 | Apache-2.0; `text_match.py` whole-term + CJK matching; `keyword_forcing.py` conflicts with the truthfulness rule
- https://survey.stackoverflow.co/ | dataset page | 2026-12-06 | survey data ODbL 1.0, contents DbCL 1.0

## Company intelligence & visa sponsor data
- https://data.sec.gov/submissions/CIK0001441816.json | API (probe) | 2026-12-06 | MongoDB, Inc. filings JSON (200 with generic UA)
- https://www.sec.gov/os/accessing-edgar-data | policy page | 2026-12-06 | HTTP 403 "Request Rate Threshold Exceeded" to generic UA (SEC requires a declared UA)
- https://api.github.com/orgs/mongodb | API (probe) | 2026-12-06 | 313 public repos; unauthenticated limit 60/h
- https://www.wikidata.org/w/api.php?action=wbsearchentities | API (probe) | 2026-12-06 | MongoDB Inc. = Q4546965
- https://www.gov.uk/government/publications/register-of-licensed-sponsors-workers | gov page | 2026-12-06 | UK licensed sponsor register
- https://www.gov.uk/api/content/government/publications/register-of-licensed-sponsors-workers | GOV.UK Content API (probe) | 2026-12-06 | current CSV attachment URL (10.9 MB, updated 2026-12-04)
- https://ind.nl/en/public-register-recognised-sponsors/public-register-regular-labour-and-highly-skilled-migrants | gov page (probe, curl) | 2026-12-06 | HTML table of about 13k rows, no CSV; includes MongoDB Netherlands B.V.
- https://www.dol.gov/agencies/eta/foreign-labor/performance | gov page | 2026-12-06 | HTTP 403 to non-browser UA; LCA disclosure files UNVERIFIED
- https://www.uscis.gov/tools/reports-and-studies/h-1b-employer-data-hub | gov page (probe) | 2026-12-06 | page reachable; data format UNVERIFIED
