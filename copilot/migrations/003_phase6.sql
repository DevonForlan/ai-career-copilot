-- 003: Premium/InMail ledger, job labels (T-05 calibration), cover letters, interview practice,
-- topic ideas, local integration mocks. All tables are local-only; nothing here is sent anywhere.

-- InMail credits are tracked MANUALLY (LinkedIn Premium has no API). Balance = SUM(delta).
CREATE TABLE IF NOT EXISTS inmail_ledger (
    id              INTEGER PRIMARY KEY,
    occurred_on     TEXT NOT NULL,                       -- YYYY-MM-DD
    kind            TEXT NOT NULL CHECK (kind IN ('grant','used','refund','expired','adjust')),
    delta           INTEGER NOT NULL,
    note            TEXT,
    application_id  INTEGER REFERENCES application(id) ON DELETE SET NULL,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

-- Insights the user copies by hand from Premium pages (e.g. applicant insights, who viewed profile).
CREATE TABLE IF NOT EXISTS premium_insight (
    id          INTEGER PRIMARY KEY,
    captured_on TEXT NOT NULL,
    kind        TEXT NOT NULL,                           -- applicant_insight | profile_views | search_appearances | note
    subject     TEXT,
    note        TEXT,
    job_id      INTEGER REFERENCES job(id) ON DELETE SET NULL,
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

-- Human judgement per job, used to calibrate the rubric (T-05). Never fed back automatically.
CREATE TABLE IF NOT EXISTS job_label (
    job_id      INTEGER PRIMARY KEY REFERENCES job(id) ON DELETE CASCADE,
    label       TEXT NOT NULL CHECK (label IN ('good','maybe','bad')),
    reason      TEXT,
    score_at_label REAL,
    rubric_version TEXT,
    labeled_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE IF NOT EXISTS cover_letter (
    id              INTEGER PRIMARY KEY,
    job_id          INTEGER REFERENCES job(id) ON DELETE SET NULL,
    application_id  INTEGER REFERENCES application(id) ON DELETE SET NULL,
    text            TEXT NOT NULL,
    report          TEXT NOT NULL,                        -- JSON: sentence -> kb item ids, unsupported claims, gaps
    provider        TEXT NOT NULL,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE IF NOT EXISTS interview_answer (
    id          INTEGER PRIMARY KEY,
    job_id      INTEGER REFERENCES job(id) ON DELETE SET NULL,
    category    TEXT NOT NULL,                            -- behavioral | technical | role | company
    question    TEXT NOT NULL,
    answer      TEXT NOT NULL,
    feedback    TEXT NOT NULL,                            -- JSON from coach.interview.feedback
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE IF NOT EXISTS topic_idea (
    id          INTEGER PRIMARY KEY,
    title       TEXT NOT NULL UNIQUE,
    rationale   TEXT,
    origin      TEXT NOT NULL,                            -- demand | feed | manual
    source_url  TEXT,
    score       REAL NOT NULL DEFAULT 0,
    status      TEXT NOT NULL DEFAULT 'new' CHECK (status IN ('new','used','dismissed')),
    post_id     INTEGER REFERENCES post(id) ON DELETE SET NULL,
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

-- Calendar entries created locally (exported as .ics for the user to import by hand). No Google API call.
CREATE TABLE IF NOT EXISTS calendar_entry (
    id              INTEGER PRIMARY KEY,
    application_id  INTEGER REFERENCES application(id) ON DELETE CASCADE,
    title           TEXT NOT NULL,
    starts_at       TEXT NOT NULL,                        -- local ISO datetime, Asia/Taipei
    minutes         INTEGER NOT NULL DEFAULT 60,
    location        TEXT,
    notes           TEXT,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

-- Reported cost per LLM call (Claude Code CLI returns total_cost_usd; API adapters may fill it later).
ALTER TABLE llm_audit ADD COLUMN cost_usd REAL;
ALTER TABLE llm_audit ADD COLUMN ok INTEGER;
