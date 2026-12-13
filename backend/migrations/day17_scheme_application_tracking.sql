-- Apply once to an existing PostgreSQL database before deploying Day 17.
CREATE TABLE IF NOT EXISTS scheme_applications (
    id SERIAL PRIMARY KEY,
    reference_number VARCHAR(40) NOT NULL UNIQUE,
    citizen_user_id INTEGER NOT NULL REFERENCES users(id),
    scheme_id INTEGER NOT NULL REFERENCES government_schemes(id),
    assigned_officer_id INTEGER REFERENCES users(id),
    status VARCHAR(40) NOT NULL DEFAULT 'DRAFT'
        CHECK (
            status IN (
                'DRAFT',
                'SUBMITTED',
                'UNDER_REVIEW',
                'ADDITIONAL_INFORMATION_REQUIRED',
                'APPROVED',
                'REJECTED'
            )
        ),
    submitted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_scheme_applications_citizen_user_id
    ON scheme_applications (citizen_user_id);
CREATE INDEX IF NOT EXISTS ix_scheme_applications_scheme_id
    ON scheme_applications (scheme_id);
CREATE INDEX IF NOT EXISTS ix_scheme_applications_assigned_officer_id
    ON scheme_applications (assigned_officer_id);
CREATE INDEX IF NOT EXISTS ix_scheme_applications_status
    ON scheme_applications (status);

CREATE TABLE IF NOT EXISTS scheme_application_history (
    id SERIAL PRIMARY KEY,
    application_id INTEGER NOT NULL REFERENCES scheme_applications(id),
    event_type VARCHAR(50) NOT NULL,
    from_status VARCHAR(40),
    to_status VARCHAR(40),
    changed_by_user_id INTEGER NOT NULL REFERENCES users(id),
    public_message VARCHAR(4000),
    internal_remark VARCHAR(2000),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_scheme_application_history_application_id
    ON scheme_application_history (application_id);
CREATE INDEX IF NOT EXISTS ix_scheme_application_history_changed_by_user_id
    ON scheme_application_history (changed_by_user_id);

ALTER TABLE notifications
    ALTER COLUMN complaint_id DROP NOT NULL;
ALTER TABLE notifications
    ADD COLUMN IF NOT EXISTS scheme_application_id INTEGER
        REFERENCES scheme_applications(id);
CREATE INDEX IF NOT EXISTS ix_notifications_scheme_application_id
    ON notifications (scheme_application_id);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'ck_notifications_single_subject'
          AND conrelid = 'notifications'::regclass
    ) THEN
        ALTER TABLE notifications
            ADD CONSTRAINT ck_notifications_single_subject
            CHECK (
                (complaint_id IS NOT NULL AND scheme_application_id IS NULL)
                OR
                (complaint_id IS NULL AND scheme_application_id IS NOT NULL)
            );
    END IF;
END
$$;
