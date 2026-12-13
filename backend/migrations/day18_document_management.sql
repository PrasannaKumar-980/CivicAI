-- Apply once to add private document metadata and audit history.
CREATE TABLE IF NOT EXISTS scheme_application_documents (
    id SERIAL PRIMARY KEY,
    application_id INTEGER NOT NULL
        REFERENCES scheme_applications(id) ON DELETE CASCADE,
    uploaded_by_user_id INTEGER NOT NULL REFERENCES users(id),
    replaces_document_id INTEGER
        REFERENCES scheme_application_documents(id),
    storage_key VARCHAR(80) NOT NULL UNIQUE,
    document_type VARCHAR(120) NOT NULL,
    file_extension VARCHAR(10) NOT NULL,
    mime_type VARCHAR(100) NOT NULL,
    size_bytes BIGINT NOT NULL,
    status VARCHAR(32) NOT NULL,
    security_scan_status VARCHAR(24) NOT NULL,
    review_remark VARCHAR(2000),
    reviewed_by_user_id INTEGER REFERENCES users(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_scheme_application_documents_status CHECK (
            status IN (
                'UPLOADED',
                'PENDING_REVIEW',
                'VERIFIED',
                'REJECTED',
                'WITHDRAWN'
            )
        ),
    CONSTRAINT ck_scheme_application_documents_scan_status CHECK (
            security_scan_status IN ('NOT_CONFIGURED', 'CLEAN', 'ERROR')
        ),
    CONSTRAINT ck_scheme_application_documents_positive_size
        CHECK (size_bytes > 0),
    CONSTRAINT uq_scheme_application_documents_replaces_document_id
        UNIQUE (replaces_document_id)
);

CREATE INDEX IF NOT EXISTS ix_scheme_application_documents_id
    ON scheme_application_documents (id);
CREATE INDEX IF NOT EXISTS ix_scheme_application_documents_application_id
    ON scheme_application_documents (application_id);
CREATE INDEX IF NOT EXISTS ix_scheme_application_documents_status
    ON scheme_application_documents (status);
CREATE INDEX IF NOT EXISTS ix_scheme_application_documents_uploaded_by_user_id
    ON scheme_application_documents (uploaded_by_user_id);

CREATE TABLE IF NOT EXISTS scheme_application_document_history (
    id SERIAL PRIMARY KEY,
    document_id INTEGER NOT NULL
        REFERENCES scheme_application_documents(id) ON DELETE CASCADE,
    actor_user_id INTEGER NOT NULL REFERENCES users(id),
    event_type VARCHAR(40) NOT NULL,
    from_status VARCHAR(32),
    to_status VARCHAR(32),
    related_document_id INTEGER
        REFERENCES scheme_application_documents(id),
    remark VARCHAR(2000),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_scheme_application_document_history_event_type CHECK (
            event_type IN (
                'uploaded',
                'replacement_submitted',
                'downloaded',
                'withdrawn',
                'verified',
                'rejected'
            )
        )
);

CREATE INDEX IF NOT EXISTS ix_scheme_application_document_history_id
    ON scheme_application_document_history (id);
CREATE INDEX IF NOT EXISTS ix_scheme_application_document_history_document_id
    ON scheme_application_document_history (document_id);
CREATE INDEX IF NOT EXISTS ix_scheme_application_document_history_actor_user_id
    ON scheme_application_document_history (actor_user_id);
