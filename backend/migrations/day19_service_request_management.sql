-- Apply after the Day 18 document-management migration.
CREATE TABLE IF NOT EXISTS service_requests (
    id SERIAL PRIMARY KEY,
    reference_number VARCHAR(40) NOT NULL UNIQUE,
    citizen_user_id INTEGER NOT NULL REFERENCES users(id),
    service_id INTEGER NOT NULL REFERENCES government_services(id),
    department_id INTEGER NOT NULL REFERENCES departments(id),
    assigned_officer_id INTEGER REFERENCES users(id),
    status VARCHAR(40) NOT NULL DEFAULT 'DRAFT',
    request_details TEXT NOT NULL,
    required_documents JSON NOT NULL DEFAULT '[]'::json,
    due_at TIMESTAMPTZ,
    submitted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_service_requests_status CHECK (
            status IN (
                'DRAFT',
                'SUBMITTED',
                'UNDER_REVIEW',
                'ADDITIONAL_INFORMATION_REQUIRED',
                'RESUBMITTED',
                'IN_PROGRESS',
                'COMPLETED',
                'REJECTED'
            )
        )
);

CREATE INDEX IF NOT EXISTS ix_service_requests_id
    ON service_requests (id);
CREATE INDEX IF NOT EXISTS ix_service_requests_citizen_user_id
    ON service_requests (citizen_user_id);
CREATE INDEX IF NOT EXISTS ix_service_requests_service_id
    ON service_requests (service_id);
CREATE INDEX IF NOT EXISTS ix_service_requests_department_id
    ON service_requests (department_id);
CREATE INDEX IF NOT EXISTS ix_service_requests_assigned_officer_id
    ON service_requests (assigned_officer_id);
CREATE INDEX IF NOT EXISTS ix_service_requests_status
    ON service_requests (status);
CREATE INDEX IF NOT EXISTS ix_service_requests_created_at
    ON service_requests (created_at);
CREATE INDEX IF NOT EXISTS ix_service_requests_due_at
    ON service_requests (due_at);

CREATE TABLE IF NOT EXISTS service_request_documents (
    id SERIAL PRIMARY KEY,
    service_request_id INTEGER NOT NULL
        REFERENCES service_requests(id) ON DELETE CASCADE,
    uploaded_by_user_id INTEGER NOT NULL REFERENCES users(id),
    storage_key VARCHAR(80) NOT NULL UNIQUE,
    document_type VARCHAR(120) NOT NULL,
    file_extension VARCHAR(10) NOT NULL,
    mime_type VARCHAR(100) NOT NULL,
    size_bytes BIGINT NOT NULL,
    security_scan_status VARCHAR(24) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_service_request_documents_scan_status CHECK (
        security_scan_status IN ('NOT_CONFIGURED', 'CLEAN', 'ERROR')
    ),
    CONSTRAINT ck_service_request_documents_positive_size CHECK (size_bytes > 0)
);

CREATE INDEX IF NOT EXISTS ix_service_request_documents_id
    ON service_request_documents (id);
CREATE INDEX IF NOT EXISTS ix_service_request_documents_service_request_id
    ON service_request_documents (service_request_id);

CREATE TABLE IF NOT EXISTS service_request_history (
    id SERIAL PRIMARY KEY,
    service_request_id INTEGER NOT NULL
        REFERENCES service_requests(id) ON DELETE CASCADE,
    changed_by_user_id INTEGER NOT NULL REFERENCES users(id),
    event_type VARCHAR(50) NOT NULL,
    from_status VARCHAR(40),
    to_status VARCHAR(40),
    public_message VARCHAR(4000),
    internal_remark VARCHAR(2000),
    related_document_id INTEGER REFERENCES service_request_documents(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_service_request_history_event_type CHECK (
            event_type IN (
                'created',
                'submitted',
                'assigned',
                'status_updated',
                'additional_information_requested',
                'additional_information_received',
                'document_uploaded',
                'document_downloaded'
            )
        )
);

CREATE INDEX IF NOT EXISTS ix_service_request_history_id
    ON service_request_history (id);
CREATE INDEX IF NOT EXISTS ix_service_request_history_service_request_id
    ON service_request_history (service_request_id);
CREATE INDEX IF NOT EXISTS ix_service_request_history_changed_by_user_id
    ON service_request_history (changed_by_user_id);

ALTER TABLE notifications
    ADD COLUMN IF NOT EXISTS service_request_id INTEGER;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'fk_notifications_service_request_id'
          AND conrelid = 'notifications'::regclass
    ) THEN
        ALTER TABLE notifications
            ADD CONSTRAINT fk_notifications_service_request_id
            FOREIGN KEY (service_request_id)
            REFERENCES service_requests(id) ON DELETE CASCADE;
    END IF;
END
$$;

CREATE INDEX IF NOT EXISTS ix_notifications_service_request_id
    ON notifications (service_request_id);

ALTER TABLE notifications
    DROP CONSTRAINT IF EXISTS ck_notifications_single_subject;
ALTER TABLE notifications
    ADD CONSTRAINT ck_notifications_single_subject CHECK (
        (complaint_id IS NOT NULL
            AND scheme_application_id IS NULL
            AND service_request_id IS NULL)
        OR
        (complaint_id IS NULL
            AND scheme_application_id IS NOT NULL
            AND service_request_id IS NULL)
        OR
        (complaint_id IS NULL
            AND scheme_application_id IS NULL
            AND service_request_id IS NOT NULL)
    );
