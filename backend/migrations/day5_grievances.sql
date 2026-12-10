-- Apply once to an existing PostgreSQL database before deploying Day 5.
ALTER TABLE complaints
    ADD COLUMN IF NOT EXISTS tracking_number VARCHAR(40),
    ADD COLUMN IF NOT EXISTS recommended_department_id INTEGER
        REFERENCES departments(id),
    ADD COLUMN IF NOT EXISTS assigned_officer_id INTEGER
        REFERENCES users(id),
    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ;

UPDATE complaints
SET tracking_number = 'CIV-' || UPPER(REPLACE(gen_random_uuid()::text, '-', ''))
WHERE tracking_number IS NULL;

UPDATE complaints
SET updated_at = COALESCE(updated_at, created_at, CURRENT_TIMESTAMP)
WHERE updated_at IS NULL;

ALTER TABLE complaints
    ALTER COLUMN tracking_number SET NOT NULL,
    ALTER COLUMN updated_at SET DEFAULT CURRENT_TIMESTAMP,
    ALTER COLUMN updated_at SET NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS ix_complaints_tracking_number
    ON complaints (tracking_number);
CREATE INDEX IF NOT EXISTS ix_complaints_recommended_department_id
    ON complaints (recommended_department_id);
CREATE INDEX IF NOT EXISTS ix_complaints_assigned_officer_id
    ON complaints (assigned_officer_id);

CREATE TABLE IF NOT EXISTS complaint_history (
    id SERIAL PRIMARY KEY,
    complaint_id INTEGER NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
    from_status VARCHAR(50),
    to_status VARCHAR(50) NOT NULL,
    changed_by_user_id INTEGER NOT NULL REFERENCES users(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_complaint_history_complaint_id
    ON complaint_history (complaint_id);
CREATE INDEX IF NOT EXISTS ix_complaint_history_changed_by_user_id
    ON complaint_history (changed_by_user_id);

INSERT INTO complaint_history (
    complaint_id, from_status, to_status, changed_by_user_id, created_at
)
SELECT c.id, NULL, c.status, c.user_id, c.created_at
FROM complaints AS c
WHERE NOT EXISTS (
    SELECT 1
    FROM complaint_history AS h
    WHERE h.complaint_id = c.id
);
