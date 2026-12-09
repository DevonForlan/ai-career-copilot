-- 005: reversible KB de-duplication. Nothing is deleted: a merged record keeps all its data and simply points
-- at the record it duplicates (merged_into). Undo = clear the pointer. kb_merge is the audit trail + review queue.
ALTER TABLE kb_item ADD COLUMN merged_into INTEGER REFERENCES kb_item(id);

CREATE TABLE IF NOT EXISTS kb_merge (
    id          INTEGER PRIMARY KEY,
    kept_id     INTEGER NOT NULL REFERENCES kb_item(id),
    merged_id   INTEGER NOT NULL REFERENCES kb_item(id),
    kind        TEXT NOT NULL,
    score       REAL NOT NULL,                      -- 0..1 combined confidence
    confidence  TEXT NOT NULL CHECK (confidence IN ('high','low')),
    method      TEXT NOT NULL,                      -- e.g. 'rules+embedding:paraphrase-multilingual-MiniLM-L12-v2'
    reasons     TEXT NOT NULL DEFAULT '[]',         -- JSON list of human-readable reasons
    status      TEXT NOT NULL DEFAULT 'suggested'
                CHECK (status IN ('suggested','applied','undone','rejected')),
    decided_by  TEXT,                               -- 'system' (auto, high confidence) | 'human'
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')),
    decided_at  TEXT,
    UNIQUE (kept_id, merged_id)
);
CREATE INDEX IF NOT EXISTS ix_kb_merge_status ON kb_merge(status);
CREATE INDEX IF NOT EXISTS ix_kb_item_merged ON kb_item(merged_into);
