CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE models (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(200) NOT NULL,
    description TEXT,
    task VARCHAR(50),
    owner VARCHAR(100),
    created_by VARCHAR(100),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_models_name ON models(name);
CREATE INDEX idx_models_owner ON models(owner);
CREATE INDEX idx_models_created_at ON models(created_at);

CREATE TABLE model_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_id UUID REFERENCES models(id) ON DELETE CASCADE,
    version VARCHAR(50),
    s3_path TEXT,
    framework VARCHAR(50),
    dataset VARCHAR(200),
    metrics JSONB,
    config JSONB,
    status VARCHAR(20) DEFAULT 'uploading',
    created_at TIMESTAMP DEFAULT NOW(),
    created_by VARCHAR(100),
    size_bytes BIGINT
);

CREATE INDEX idx_versions_model_id ON model_versions(model_id);
CREATE INDEX idx_versions_framework ON model_versions(framework);
CREATE INDEX idx_versions_dataset ON model_versions(dataset);
CREATE INDEX idx_versions_status ON model_versions(status);

CREATE TABLE audit_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR(100),
    action VARCHAR(50),
    entity_type VARCHAR(50),
    entity_id UUID,
    old_value JSONB,
    new_value JSONB,
    timestamp TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_audit_entity ON audit_log(entity_type, entity_id);
CREATE INDEX idx_audit_timestamp ON audit_log(timestamp);