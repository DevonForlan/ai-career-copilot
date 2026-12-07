-- 004: indexes for the jobs list at ~9k postings (measured 2026-12-07: companies list 22 s, job list 2.5 s).
-- Job rows are wide (description + raw JSON), so table scans are slow; these indexes let SQLite avoid them.
CREATE INDEX IF NOT EXISTS ix_job_company_open ON job(company, closed_at);
CREATE INDEX IF NOT EXISTS ix_job_list_cover ON job(closed_at, id, company, title, location, workplace, url,
                                                    posted_at, first_seen_at, triage, source);
CREATE INDEX IF NOT EXISTS ix_job_fact_type ON job_fact(job_id, fact_type, value);
CREATE INDEX IF NOT EXISTS ix_job_match_score ON job_match(hard_fail, score);
