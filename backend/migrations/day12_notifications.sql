-- Apply once to an existing PostgreSQL database before deploying Day 12.
CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    complaint_id INTEGER NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
    event_key VARCHAR(100) NOT NULL,
    title VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_notifications_event_key
    ON notifications (event_key);
CREATE INDEX IF NOT EXISTS ix_notifications_user_id
    ON notifications (user_id);
CREATE INDEX IF NOT EXISTS ix_notifications_complaint_id
    ON notifications (complaint_id);
CREATE INDEX IF NOT EXISTS ix_notifications_is_read
    ON notifications (is_read);
