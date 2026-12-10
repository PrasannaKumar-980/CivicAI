-- Apply once to an existing PostgreSQL database before deploying Day 6.
CREATE TABLE IF NOT EXISTS government_schemes (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    category VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    eligibility_criteria TEXT NOT NULL,
    required_documents JSON NOT NULL DEFAULT '[]'::json,
    application_procedure TEXT NOT NULL,
    source_url VARCHAR(2048) NOT NULL,
    last_verified_at DATE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_government_schemes_name
    ON government_schemes (name);
CREATE INDEX IF NOT EXISTS ix_government_schemes_category
    ON government_schemes (category);
CREATE INDEX IF NOT EXISTS ix_government_schemes_is_active
    ON government_schemes (is_active);
