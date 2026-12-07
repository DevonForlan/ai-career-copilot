-- 002: Phase 1–5 application tables. See docs/architecture/DATA_MODEL.md.

-- Key/value settings (non-secret). Secrets live in Windows Credential Manager (copilot/secrets.py).
CREATE TABLE IF NOT EXISTS setting (
    key         TEXT PRIMARY KEY,
    value       TEXT NOT NULL,                       -- JSON
    updated_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

-- OAuth tokens, Fernet-encrypted; the key is in Credential Manager (token sets exceed its 2560-byte blob limit).
CREATE TABLE IF NOT EXISTS oauth_token (
    provider    TEXT PRIMARY KEY,                    -- linkedin | google
    ciphertext  BLOB NOT NULL,
    scope       TEXT,
    subject     TEXT,                                -- e.g. urn:li:person:xxx (not secret)
    expires_at  TEXT,
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

-- Idempotent imports: the same LinkedIn export row never creates two KB items.
ALTER TABLE kb_item ADD COLUMN external_key TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS ux_kb_external ON kb_item(external_key) WHERE external_key IS NOT NULL;

CREATE TABLE IF NOT EXISTS import_run (
    id          INTEGER PRIMARY KEY,
    kind        TEXT NOT NULL,                       -- linkedin_export
    file_name   TEXT NOT NULL,
    file_sha256 TEXT NOT NULL,
    report      TEXT NOT NULL,                       -- JSON: files found, columns, rows, created/updated/skipped
    imported_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

-- Job triage (separate from applications).
ALTER TABLE job ADD COLUMN triage TEXT NOT NULL DEFAULT 'new';   -- new | shortlisted | ignored

-- Content: the diagram DSL source lives with the post so text and visual stay in sync.
ALTER TABLE post ADD COLUMN visual_spec TEXT;
ALTER TABLE post ADD COLUMN extras TEXT;              -- JSON: hashtags, suggested time, image suggestion, zh translation

ALTER TABLE application ADD COLUMN url TEXT;
ALTER TABLE application ADD COLUMN notes TEXT;

-- Every generated resume is kept (version control + truthfulness evidence).
CREATE TABLE IF NOT EXISTS resume_version (
    id              INTEGER PRIMARY KEY,
    application_id  INTEGER REFERENCES application(id) ON DELETE SET NULL,
    job_id          INTEGER REFERENCES job(id) ON DELETE SET NULL,
    label           TEXT NOT NULL,
    content_md      TEXT NOT NULL,
    content_sha256  TEXT NOT NULL,
    docx_path       TEXT,
    pdf_path        TEXT,
    truthfulness    TEXT NOT NULL,                    -- JSON report
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now'))
);

CREATE VIEW IF NOT EXISTS v_job_list AS
SELECT j.id, j.company, j.title, j.location, j.workplace, j.url, j.posted_at, j.first_seen_at, j.triage, j.source,
       m.score, m.hard_fail, m.rubric_version,
       (SELECT value FROM job_fact f WHERE f.job_id = j.id AND f.fact_type = 'visa' LIMIT 1) AS visa
FROM job j LEFT JOIN job_match m ON m.job_id = j.id
WHERE j.closed_at IS NULL;
