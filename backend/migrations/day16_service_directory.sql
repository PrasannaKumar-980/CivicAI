-- Apply once to an existing PostgreSQL database before deploying Day 16.
ALTER TABLE departments
    ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE;
ALTER TABLE departments
    ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP;

CREATE TABLE IF NOT EXISTS government_services (
    id SERIAL PRIMARY KEY,
    department_id INTEGER NOT NULL REFERENCES departments(id),
    name VARCHAR(200) NOT NULL,
    category VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    eligibility_information TEXT NOT NULL,
    required_documents JSON NOT NULL DEFAULT '[]'::json,
    application_procedure TEXT NOT NULL,
    source_url VARCHAR(2048) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_government_services_name
    ON government_services (name);
CREATE INDEX IF NOT EXISTS ix_government_services_category
    ON government_services (category);
CREATE INDEX IF NOT EXISTS ix_government_services_department_id
    ON government_services (department_id);
CREATE INDEX IF NOT EXISTS ix_government_services_is_active
    ON government_services (is_active);

CREATE TABLE IF NOT EXISTS department_update_history (
    id SERIAL PRIMARY KEY,
    department_id INTEGER NOT NULL REFERENCES departments(id),
    changed_by_user_id INTEGER NOT NULL REFERENCES users(id),
    action VARCHAR(30) NOT NULL,
    snapshot JSON NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_department_update_history_department_id
    ON department_update_history (department_id);
CREATE INDEX IF NOT EXISTS ix_department_update_history_changed_by_user_id
    ON department_update_history (changed_by_user_id);

CREATE TABLE IF NOT EXISTS government_service_update_history (
    id SERIAL PRIMARY KEY,
    service_id INTEGER NOT NULL REFERENCES government_services(id) ON DELETE CASCADE,
    changed_by_user_id INTEGER NOT NULL REFERENCES users(id),
    action VARCHAR(30) NOT NULL,
    snapshot JSON NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_government_service_update_history_service_id
    ON government_service_update_history (service_id);
CREATE INDEX IF NOT EXISTS ix_government_service_update_history_changed_by_user_id
    ON government_service_update_history (changed_by_user_id);
