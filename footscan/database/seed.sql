-- ============================================================
-- FootScan — Seed Data (Development Only)
-- ============================================================

-- Insert base consent record version
-- (Actual seed data is created via Django management commands)

-- Verify schema loaded correctly
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'users') THEN
        RAISE EXCEPTION 'Schema not loaded — run schema.sql first';
    END IF;
    RAISE NOTICE 'FootScan schema verified. Ready for Django migrations.';
END $$;