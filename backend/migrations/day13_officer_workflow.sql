-- Apply once to an existing PostgreSQL database before deploying Day 13.
ALTER TABLE users
    ADD COLUMN IF NOT EXISTS department_id INTEGER REFERENCES departments(id);

ALTER TABLE complaints
    ADD COLUMN IF NOT EXISTS resolution_note TEXT;

CREATE INDEX IF NOT EXISTS ix_users_department_id
    ON users (department_id);

CREATE TABLE IF NOT EXISTS complaint_actions (
    id SERIAL PRIMARY KEY,
    complaint_id INTEGER NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
    officer_id INTEGER NOT NULL REFERENCES users(id),
    action_type VARCHAR(50) NOT NULL,
    from_status VARCHAR(50),
    to_status VARCHAR(50),
    remark TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_complaint_actions_complaint_id
    ON complaint_actions (complaint_id);
CREATE INDEX IF NOT EXISTS ix_complaint_actions_officer_id
    ON complaint_actions (officer_id);
CREATE INDEX IF NOT EXISTS ix_complaint_actions_action_type
    ON complaint_actions (action_type);
