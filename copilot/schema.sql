-- AI Career Copilot — SQLite schema (Phase 0 PoC; becomes the Phase 1 baseline)
-- Design rationale: docs/architecture/DATA_MODEL.md. Change both together.
-- Conventions: TEXT ISO-8601 UTC timestamps; JSON stored as TEXT (json1 functions available);
-- every user-authored knowledge record carries evidence + verification + visibility flags.

PRAGMA foreign_keys = ON;

------------------------------------------------------------------------
-- Personal Career Knowledge Base
------------------------------------------------------------------------
-- One generic table for KB items keeps the schema small; `kind` selects the shape of `body`.
-- kind: profile | goal | education | experience | project | skill | certification |
--       achievement | story | writing_sample | note | learning
CREATE TABLE IF NOT EXISTS kb_item (
    id                  INTEGER PRIMARY KEY,
    kind                TEXT NOT NULL,
    title               TEXT NOT NULL,
    body                TEXT NOT NULL DEFAULT '{}',          -- JSON
    parent_id           INTEGER REFERENCES kb_item(id),      -- e.g. achievement -> experience
    evidence_source     TEXT,                                -- "payslip 2023", "github.com/..", "self-reported"
    verification        TEXT NOT NULL DEFAULT 'unverified'
                        CHECK (verification IN ('verified','self_reported','unverified')),
    confidentiality     TEXT NOT NULL DEFAULT 'private'
                        CHECK (confidentiality IN ('public','personal','private','confidential','secret')),
    allowed_for_resume  INTEGER NOT NULL DEFAULT 0,
    allowed_for_public  INTEGER NOT NULL DEFAULT 0,          -- LinkedIn posts, portfolio
    allowed_for_llm     INTEGER NOT NULL DEFAULT 0,          -- may be sent to an external LLM API
    retention           TEXT NOT NULL DEFAULT 'keep',        -- keep | review_yearly | delete_after:<date>
    created_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
    updated_at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
    -- Hard invariant: confidential/secret data can never be marked shareable.
    CHECK (NOT (confidentiality IN ('confidential','secret')
                AND (allowed_for_resume = 1 OR allowed_for_public = 1 OR allowed_for_llm = 1)))
);
CREATE INDEX IF NOT EXISTS ix_kb_kind ON kb_item(kind);

-- Skills the user has, with evidence pointers into kb_item (experience/project/cert).
CREATE TABLE IF NOT EXISTS user_skill (
    skill           TEXT PRIMARY KEY,          -- canonical name from the skill taxonomy
    level           TEXT NOT NULL CHECK (level IN ('expert','proficient','working','learning')),
    years           REAL,
    evidence_item   INTEGER REFERENCES kb_item(id),
    verification    TEXT NOT NULL DEFAULT 'self_reported'
);

------------------------------------------------------------------------
-- Jobs (Module B)
------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS company (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE,
    ats         TEXT,                 -- greenhouse | lever | ashby | smartrecruiters | manual
    board_token TEXT,
    status      TEXT NOT NULL DEFAULT 'neutral' CHECK (status IN ('target','neutral','blocked')),
    notes       TEXT
);

CREATE TABLE IF NOT EXISTS job (
    id              INTEGER PRIMARY KEY,
    source          TEXT NOT NULL,                -- greenhouse | lever | ashby | manual | ...
    source_job_id   TEXT NOT NULL,
    fingerprint     TEXT NOT NULL,                -- cross-source dedup key (company|title|location normalized)
    company         TEXT NOT NULL,
    title           TEXT NOT NULL,
    location        TEXT,
    country         TEXT,
    workplace       TEXT CHECK (workplace IN ('remote','hybrid','onsite','unknown')),
    employment_type TEXT,
    salary_min      REAL,
    salary_max      REAL,
    salary_currency TEXT,
    url             TEXT,
    description     TEXT,                         -- plain text, UNTRUSTED input
    posted_at       TEXT,
    first_seen_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
    last_seen_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
    closed_at       TEXT,
    raw             TEXT,                         -- original JSON for re-parsing
    UNIQUE (source, source_job_id)
);
CREATE INDEX IF NOT EXISTS ix_job_fp ON job(fingerprint);

-- Structured facts extracted from a JD; every fact keeps the JD span that justifies it.
CREATE TABLE IF NOT EXISTS job_fact (
    id          INTEGER PRIMARY KEY,
    job_id      INTEGER NOT NULL REFERENCES job(id) ON DELETE CASCADE,
    fact_type   TEXT NOT NULL,     -- skill_required | skill_preferred | min_years | seniority | visa | relocation | language | remote
    value       TEXT NOT NULL,
    evidence    TEXT,              -- verbatim JD span (NULL only for NOT_SPECIFIED/UNKNOWN)
    extractor   TEXT NOT NULL      -- rules:v1 | llm:<model>
);
CREATE INDEX IF NOT EXISTS ix_job_fact_job ON job_fact(job_id);

CREATE TABLE IF NOT EXISTS job_match (
    job_id          INTEGER PRIMARY KEY REFERENCES job(id) ON DELETE CASCADE,
    rubric_version  TEXT NOT NULL,
    score           REAL NOT NULL,                -- 0..100, computed, never LLM-generated
    hard_fail       TEXT,                         -- reason when a hard filter excludes the job
    report          TEXT NOT NULL,                -- JSON: per-dimension score + evidence
    computed_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

------------------------------------------------------------------------
-- Applications (Module C)
------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS application (
    id          INTEGER PRIMARY KEY,
    job_id      INTEGER REFERENCES job(id),
    company     TEXT NOT NULL,
    title       TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'discovered' CHECK (status IN (
                  'discovered','interested','shortlisted','preparing','applied','recruiter_replied',
                  'screening','interviewing','technical_interview','final_interview',
                  'offer','rejected','withdrawn')),
    resume_version TEXT,
    applied_at  TEXT,
    next_action TEXT,
    next_action_due TEXT,
    updated_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE IF NOT EXISTS application_event (
    id              INTEGER PRIMARY KEY,
    application_id  INTEGER NOT NULL REFERENCES application(id) ON DELETE CASCADE,
    from_status     TEXT,
    to_status       TEXT NOT NULL,
    source          TEXT NOT NULL,      -- manual | email:<message-id> | calendar:<event-id>
    dedup_key       TEXT UNIQUE,        -- same email processed twice => no duplicate event
    occurred_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
    note            TEXT
);

------------------------------------------------------------------------
-- Content Studio (Module A)
------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS source (
    id              INTEGER PRIMARY KEY,
    url             TEXT NOT NULL UNIQUE,   -- canonicalized
    title           TEXT,
    publisher       TEXT,
    source_class    TEXT CHECK (source_class IN ('primary','secondary')),
    reliability     INTEGER CHECK (reliability BETWEEN 1 AND 5),
    published_at    TEXT,
    updated_at      TEXT,
    fetched_at      TEXT,
    content_hash    TEXT,
    text            TEXT                    -- extracted text, UNTRUSTED
);

CREATE TABLE IF NOT EXISTS post (
    id              INTEGER PRIMARY KEY,
    topic           TEXT NOT NULL,
    pillar          TEXT,
    post_type       TEXT,                   -- deep_dive | lessons | comparison | troubleshooting | ...
    state           TEXT NOT NULL DEFAULT 'idea' CHECK (state IN (
                      'idea','researching','brief_ready','drafting','in_review',
                      'changes_requested','approved','scheduled','publishing','published','failed','archived')),
    brief           TEXT,                   -- JSON research brief (claims -> source ids)
    draft           TEXT,
    review          TEXT,                   -- JSON: fact-check / confidentiality / originality results
    approved_at     TEXT,                   -- set ONLY by a human action in the UI/CLI
    approved_hash   TEXT,                   -- sha256 of the exact text approved; edits invalidate approval
    scheduled_for   TEXT,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
    updated_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE TABLE IF NOT EXISTS post_source (
    post_id     INTEGER NOT NULL REFERENCES post(id) ON DELETE CASCADE,
    source_id   INTEGER NOT NULL REFERENCES source(id),
    PRIMARY KEY (post_id, source_id)
);

CREATE TABLE IF NOT EXISTS workflow_event (
    id          INTEGER PRIMARY KEY,
    entity      TEXT NOT NULL,              -- post:<id> | application:<id>
    from_state  TEXT,
    to_state    TEXT NOT NULL,
    actor       TEXT NOT NULL,              -- human | system | llm:<model>
    detail      TEXT,
    at          TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

-- Manually entered or CSV-imported analytics (LinkedIn member analytics are not available
-- to self-serve apps — see docs/research/LINKEDIN_API_FEASIBILITY.md).
CREATE TABLE IF NOT EXISTS post_metric (
    post_id     INTEGER NOT NULL REFERENCES post(id) ON DELETE CASCADE,
    captured_on TEXT NOT NULL,
    impressions INTEGER, reactions INTEGER, comments INTEGER, reposts INTEGER,
    source      TEXT NOT NULL DEFAULT 'manual',   -- manual | csv | api
    PRIMARY KEY (post_id, captured_on)
);

------------------------------------------------------------------------
-- Outbound actions (publishing, email, messages) — the only path off the machine
------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS outbox (
    id              INTEGER PRIMARY KEY,
    idempotency_key TEXT NOT NULL UNIQUE,   -- e.g. linkedin-post:<post_id>:<approved_hash>
    action          TEXT NOT NULL,          -- linkedin.post | gmail.draft | ...
    payload         TEXT NOT NULL,          -- JSON
    state           TEXT NOT NULL DEFAULT 'pending' CHECK (state IN (
                      'pending','in_flight','succeeded','failed_retryable','failed_permanent','needs_reconcile')),
    attempts        INTEGER NOT NULL DEFAULT 0,
    next_attempt_at TEXT,
    external_id     TEXT,                   -- e.g. urn:li:share:...
    last_error      TEXT,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
    updated_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

-- Every call that sends data to an external AI service is logged (payload hash, not payload).
CREATE TABLE IF NOT EXISTS llm_audit (
    id              INTEGER PRIMARY KEY,
    provider        TEXT NOT NULL,
    model           TEXT,
    purpose         TEXT NOT NULL,
    payload_sha256  TEXT NOT NULL,
    redactions      INTEGER NOT NULL DEFAULT 0,
    blocked         INTEGER NOT NULL DEFAULT 0,
    at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

------------------------------------------------------------------------
-- Views: statistics computed live from raw records (no aggregate tables)
------------------------------------------------------------------------
CREATE VIEW IF NOT EXISTS v_application_funnel AS
SELECT status, COUNT(*) AS n FROM application GROUP BY status;

CREATE VIEW IF NOT EXISTS v_skill_demand AS
SELECT value AS skill,
       SUM(fact_type = 'skill_required')  AS required_in,
       SUM(fact_type = 'skill_preferred') AS preferred_in,
       COUNT(DISTINCT job_id)             AS jobs
FROM job_fact
WHERE fact_type IN ('skill_required','skill_preferred')
GROUP BY value;

CREATE VIEW IF NOT EXISTS v_skill_gap AS
SELECT d.skill, d.jobs, d.required_in
FROM v_skill_demand d
LEFT JOIN user_skill u ON u.skill = d.skill
WHERE u.skill IS NULL;
