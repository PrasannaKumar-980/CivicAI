-- Apply once to an existing PostgreSQL database before deploying Day 14.
ALTER TABLE government_schemes
    ADD COLUMN IF NOT EXISTS eligibility_rules JSON NOT NULL DEFAULT '{}'::json;

CREATE TABLE IF NOT EXISTS scheme_update_history (
    id SERIAL PRIMARY KEY,
    scheme_id INTEGER NOT NULL REFERENCES government_schemes(id) ON DELETE CASCADE,
    changed_by_user_id INTEGER NOT NULL REFERENCES users(id),
    action VARCHAR(30) NOT NULL,
    snapshot JSON NOT NULL DEFAULT '{}'::json,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_scheme_update_history_scheme_id
    ON scheme_update_history (scheme_id);
CREATE INDEX IF NOT EXISTS ix_scheme_update_history_changed_by_user_id
    ON scheme_update_history (changed_by_user_id);
