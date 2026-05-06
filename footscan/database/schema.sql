-- ============================================================
-- FootScan Platform — PostgreSQL Schema
-- Compatible with PostgreSQL 14+
-- Import: psql -U footscan_user -d footscan_db -f schema.sql
-- ============================================================

-- Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ============================================================
-- ENUM TYPES
-- ============================================================

CREATE TYPE user_role AS ENUM ('user', 'admin', 'superadmin');

CREATE TYPE otp_purpose AS ENUM ('email_verify', 'password_reset');

CREATE TYPE consent_type AS ENUM ('manufacturing', 'ml_training', 'marketing');

CREATE TYPE scan_status AS ENUM (
    'initiated', 'uploading', 'queued',
    'processing', 'completed', 'failed', 'cancelled'
);

CREATE TYPE scan_angle AS ENUM (
    'top', 'left', 'right', 'heel',
    'toe', 'angle_45', 'sole', 'extra_1', 'extra_2'
);

CREATE TYPE arch_type AS ENUM ('flat', 'neutral', 'high', 'unknown');

CREATE TYPE order_status AS ENUM (
    'received', 'priced', 'payment_pending',
    'payment_confirmed', 'in_production', 'quality_check',
    'shipping', 'out_for_delivery', 'delivered',
    'cancelled', 'refund_requested', 'refunded'
);

CREATE TYPE audit_action AS ENUM (
    'register', 'login', 'logout', 'login_failed',
    'password_change', 'password_reset', 'email_verify',
    'scan_upload', 'stl_download', 'consent_grant',
    'consent_revoke', 'data_export', 'data_delete',
    'account_restrict', 'malware_detected',
    'order_create', 'profile_update'
);

-- ============================================================
-- USERS
-- ============================================================

CREATE TABLE users (
    id              UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    email           VARCHAR(254) NOT NULL UNIQUE,
    password        VARCHAR(128) NOT NULL,
    role            user_role   NOT NULL DEFAULT 'user',
    is_active       BOOLEAN     NOT NULL DEFAULT FALSE,
    is_staff        BOOLEAN     NOT NULL DEFAULT FALSE,
    is_superuser    BOOLEAN     NOT NULL DEFAULT FALSE,
    is_restricted   BOOLEAN     NOT NULL DEFAULT FALSE,
    email_verified  BOOLEAN     NOT NULL DEFAULT FALSE,
    last_login      TIMESTAMPTZ,
    last_login_ip   INET,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_users_email        ON users (email);
CREATE INDEX idx_users_role         ON users (role);
CREATE INDEX idx_users_is_active    ON users (is_active);
CREATE INDEX idx_users_created_at   ON users (created_at);

-- ============================================================
-- PROFILES
-- ============================================================

CREATE TABLE profiles (
    id            UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id       UUID        NOT NULL UNIQUE REFERENCES users (id) ON DELETE CASCADE,
    first_name    VARCHAR(100) NOT NULL DEFAULT '',
    last_name     VARCHAR(100) NOT NULL DEFAULT '',
    phone         VARCHAR(20)  NOT NULL DEFAULT '',
    avatar_key    VARCHAR(500) NOT NULL DEFAULT '',
    date_of_birth DATE,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_profiles_user_id ON profiles (user_id);

-- ============================================================
-- ADDRESSES
-- ============================================================

CREATE TABLE addresses (
    id          UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID        NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    label       VARCHAR(50)  NOT NULL DEFAULT 'Home',
    line1       VARCHAR(255) NOT NULL,
    line2       VARCHAR(255) NOT NULL DEFAULT '',
    city        VARCHAR(100) NOT NULL,
    state       VARCHAR(100) NOT NULL DEFAULT '',
    postcode    VARCHAR(20)  NOT NULL,
    country     CHAR(2)      NOT NULL,           -- ISO 3166-1 alpha-2
    is_default  BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_addresses_user_id    ON addresses (user_id);
CREATE INDEX idx_addresses_is_default ON addresses (user_id, is_default);

-- Enforce only one default per user
CREATE UNIQUE INDEX idx_addresses_one_default
    ON addresses (user_id)
    WHERE is_default = TRUE;

-- ============================================================
-- CONSENT RECORDS (GDPR Article 7)
-- Never hard-delete these — legal requirement
-- ============================================================

CREATE TABLE consent_records (
    id           UUID         PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id      UUID         REFERENCES users (id) ON DELETE SET NULL,
    consent_type consent_type NOT NULL,
    is_granted   BOOLEAN      NOT NULL DEFAULT FALSE,
    granted_at   TIMESTAMPTZ,
    revoked_at   TIMESTAMPTZ,
    ip_address   INET,
    user_agent   TEXT         NOT NULL DEFAULT '',
    version      VARCHAR(20)  NOT NULL DEFAULT '1.0',
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_consent_user_type    ON consent_records (user_id, consent_type, is_granted);
CREATE INDEX idx_consent_created_at   ON consent_records (created_at);

-- ============================================================
-- OTP CODES
-- ============================================================

CREATE TABLE otp_codes (
    id          UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID        NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    purpose     otp_purpose NOT NULL,
    code_hash   VARCHAR(128) NOT NULL,
    is_used     BOOLEAN      NOT NULL DEFAULT FALSE,
    expires_at  TIMESTAMPTZ  NOT NULL,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    used_at     TIMESTAMPTZ
);

CREATE INDEX idx_otp_user_purpose ON otp_codes (user_id, purpose, is_used);
CREATE INDEX idx_otp_expires_at   ON otp_codes (expires_at);

-- ============================================================
-- SCANS
-- ============================================================

CREATE TABLE scans (
    id               UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id          UUID        NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    status           scan_status NOT NULL DEFAULT 'initiated',
    celery_task_id   VARCHAR(255) NOT NULL DEFAULT '',
    error_message    TEXT         NOT NULL DEFAULT '',
    retry_count      SMALLINT     NOT NULL DEFAULT 0,
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    completed_at     TIMESTAMPTZ
);

CREATE INDEX idx_scans_user_id        ON scans (user_id);
CREATE INDEX idx_scans_status         ON scans (user_id, status);
CREATE INDEX idx_scans_celery_task_id ON scans (celery_task_id);
CREATE INDEX idx_scans_created_at     ON scans (created_at);

-- ============================================================
-- SCAN IMAGES
-- ============================================================

CREATE TABLE scan_images (
    id           UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    scan_id      UUID        NOT NULL REFERENCES scans (id) ON DELETE CASCADE,
    angle        scan_angle  NOT NULL,
    s3_key       VARCHAR(500) NOT NULL,
    file_size_kb INTEGER      NOT NULL DEFAULT 0,
    mime_type    VARCHAR(50)  NOT NULL DEFAULT 'image/jpeg',
    is_verified  BOOLEAN      NOT NULL DEFAULT FALSE,   -- passed ClamAV + MIME
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    UNIQUE (scan_id, angle)
);

CREATE INDEX idx_scan_images_scan_id ON scan_images (scan_id);
CREATE INDEX idx_scan_images_angle   ON scan_images (scan_id, angle);

-- ============================================================
-- FOOT MEASUREMENTS
-- ============================================================

CREATE TABLE foot_measurements (
    id               UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    scan_id          UUID        NOT NULL UNIQUE REFERENCES scans (id) ON DELETE CASCADE,
    foot_length_mm   FLOAT       NOT NULL CHECK (foot_length_mm BETWEEN 150 AND 340),
    foot_width_mm    FLOAT       NOT NULL CHECK (foot_width_mm  BETWEEN 60  AND 160),
    arch_height_mm   FLOAT       CHECK (arch_height_mm BETWEEN 0 AND 80),
    arch_type        arch_type   NOT NULL DEFAULT 'unknown',
    scale_factor     FLOAT,
    confidence_score FLOAT       CHECK (confidence_score BETWEEN 0 AND 1),
    raw_pca_data     JSONB       NOT NULL DEFAULT '{}',
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_foot_measurements_scan_id   ON foot_measurements (scan_id);
CREATE INDEX idx_foot_measurements_arch_type ON foot_measurements (arch_type);

-- ============================================================
-- FOOT MODELS (generated STL)
-- ============================================================

CREATE TABLE foot_models (
    id                         UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id                    UUID        NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    scan_id                    UUID        NOT NULL UNIQUE REFERENCES scans (id) ON DELETE CASCADE,
    measurement_id             UUID        REFERENCES foot_measurements (id) ON DELETE SET NULL,
    stl_s3_key                 VARCHAR(500) NOT NULL,
    preview_glb_key            VARCHAR(500) NOT NULL DEFAULT '',
    thumbnail_key              VARCHAR(500) NOT NULL DEFAULT '',
    base_stl_template          VARCHAR(100) NOT NULL DEFAULT '',
    mesh_vertex_count          INTEGER      NOT NULL DEFAULT 0,
    is_valid_for_manufacturing BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at                 TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at                 TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_foot_models_user_id    ON foot_models (user_id);
CREATE INDEX idx_foot_models_created_at ON foot_models (user_id, created_at);

-- ============================================================
-- CUSTOMIZATIONS (color zones)
-- ============================================================

CREATE TABLE customizations (
    id             UUID         PRIMARY KEY DEFAULT uuid_generate_v4(),
    foot_model_id  UUID         NOT NULL REFERENCES foot_models (id) ON DELETE CASCADE,
    user_id        UUID         NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    name           VARCHAR(100) NOT NULL DEFAULT 'My Design',
    is_active      BOOLEAN      NOT NULL DEFAULT FALSE,
    zones          JSONB        NOT NULL DEFAULT '{}',
    -- zones: {"upper":"#FF0000","sole":"#000000","laces":"#FFFFFF","toe_cap":"#333333"}
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_customizations_foot_model ON customizations (foot_model_id);
CREATE INDEX idx_customizations_user_id    ON customizations (user_id);
CREATE INDEX idx_customizations_is_active  ON customizations (foot_model_id, is_active);

-- Enforce only one active customization per model
CREATE UNIQUE INDEX idx_customizations_one_active
    ON customizations (foot_model_id)
    WHERE is_active = TRUE;

-- ============================================================
-- ORDERS
-- ============================================================

CREATE TABLE orders (
    id               UUID         PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id          UUID         NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    foot_model_id    UUID         NOT NULL REFERENCES foot_models (id) ON DELETE RESTRICT,
    customization_id UUID         REFERENCES customizations (id) ON DELETE SET NULL,
    address_id       UUID         REFERENCES addresses (id) ON DELETE RESTRICT,
    status           order_status NOT NULL DEFAULT 'received',
    price            NUMERIC(10,2),
    currency         CHAR(3)      NOT NULL DEFAULT 'USD',
    notes            TEXT         NOT NULL DEFAULT '',
    tracking_number  VARCHAR(100) NOT NULL DEFAULT '',
    tracking_url     VARCHAR(500) NOT NULL DEFAULT '',
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_orders_user_id    ON orders (user_id);
CREATE INDEX idx_orders_status     ON orders (status);
CREATE INDEX idx_orders_created_at ON orders (created_at);

-- ============================================================
-- ORDER STATUS LOGS
-- ============================================================

CREATE TABLE order_status_logs (
    id          UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id    UUID        NOT NULL REFERENCES orders (id) ON DELETE CASCADE,
    from_status order_status NOT NULL,
    to_status   order_status NOT NULL,
    updated_by  UUID        REFERENCES users (id) ON DELETE SET NULL,
    note        TEXT        NOT NULL DEFAULT '',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_order_status_logs_order_id   ON order_status_logs (order_id);
CREATE INDEX idx_order_status_logs_created_at ON order_status_logs (created_at);

-- ============================================================
-- AUDIT LOGS (GDPR Article 30)
-- Never delete these
-- ============================================================

CREATE TABLE audit_logs (
    id         UUID         PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id    UUID         REFERENCES users (id) ON DELETE SET NULL,
    action     audit_action NOT NULL,
    ip_address INET,
    user_agent TEXT         NOT NULL DEFAULT '',
    success    BOOLEAN      NOT NULL DEFAULT TRUE,
    detail     JSONB        NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_logs_user_id    ON audit_logs (user_id);
CREATE INDEX idx_audit_logs_action     ON audit_logs (action);
CREATE INDEX idx_audit_logs_created_at ON audit_logs (created_at);
CREATE INDEX idx_audit_logs_ip         ON audit_logs (ip_address);

-- ============================================================
-- TRIGGERS — auto-update updated_at
-- ============================================================

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_profiles_updated_at
    BEFORE UPDATE ON profiles
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_addresses_updated_at
    BEFORE UPDATE ON addresses
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_scans_updated_at
    BEFORE UPDATE ON scans
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_foot_models_updated_at
    BEFORE UPDATE ON foot_models
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_customizations_updated_at
    BEFORE UPDATE ON customizations
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_orders_updated_at
    BEFORE UPDATE ON orders
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ============================================================
-- VIEWS (for admin dashboard)
-- ============================================================

CREATE VIEW vw_order_summary AS
SELECT
    o.id,
    o.status,
    o.price,
    o.currency,
    o.created_at,
    u.email         AS user_email,
    p.first_name    AS user_first_name,
    p.last_name     AS user_last_name,
    fm.id           AS foot_model_id,
    m.arch_type,
    m.foot_length_mm,
    m.foot_width_mm
FROM orders o
JOIN users u          ON o.user_id       = u.id
LEFT JOIN profiles p  ON u.id            = p.user_id
JOIN foot_models fm   ON o.foot_model_id = fm.id
LEFT JOIN foot_measurements m ON fm.measurement_id = m.id;

CREATE VIEW vw_user_summary AS
SELECT
    u.id,
    u.email,
    u.role,
    u.is_active,
    u.is_restricted,
    u.created_at,
    p.first_name,
    p.last_name,
    COUNT(DISTINCT s.id)  AS total_scans,
    COUNT(DISTINCT o.id)  AS total_orders,
    MAX(o.created_at)     AS last_order_at,
    BOOL_OR(CASE WHEN cr.consent_type = 'ml_training' AND cr.is_granted THEN TRUE END) AS ml_consent_granted
FROM users u
LEFT JOIN profiles p           ON u.id = p.user_id
LEFT JOIN scans s              ON u.id = s.user_id
LEFT JOIN orders o             ON u.id = o.user_id
LEFT JOIN consent_records cr   ON u.id = cr.user_id
GROUP BY u.id, p.first_name, p.last_name;

-- ============================================================
-- PERMISSIONS (row-level security ready)
-- ============================================================

-- Grant minimum required permissions to app user
-- Run as superuser after creating footscan_user
-- GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO footscan_user;
-- GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO footscan_user;
-- GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO footscan_user;