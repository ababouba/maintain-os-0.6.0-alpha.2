-- RLS and audit smoke test (REQ-PLT-030, REQ-PLT-031, REQ-SEC-003). Run against a scratch database after 0001_core.sql as a superuser.
-- Expected: tenant A sees 1 site and 1 tenant row; cross-tenant insert blocked; zero tenant tables without policy; audit update blocked.
DO $$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='app_user') THEN CREATE ROLE app_user LOGIN PASSWORD 'x' NOSUPERUSER; END IF; END $$;
GRANT USAGE ON SCHEMA public, app TO app_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_user;
GRANT EXECUTE ON FUNCTION app.current_tenant() TO app_user;
INSERT INTO tenant(id,name) VALUES ('00000000-0000-0000-0000-00000000000a','A'),('00000000-0000-0000-0000-00000000000b','B');
INSERT INTO site(id,tenant_id,code,name,timezone) VALUES ('10000000-0000-0000-0000-00000000000a','00000000-0000-0000-0000-00000000000a','S1','{"en":"A"}','UTC'),('10000000-0000-0000-0000-00000000000b','00000000-0000-0000-0000-00000000000b','S1','{"en":"B"}','UTC');
SET ROLE app_user;
SET app.tenant_id = '00000000-0000-0000-0000-00000000000a';
SELECT 'tenant A sees sites:' AS t, count(*) FROM site;
SELECT 'tenant A sees tenant rows (expected 1):' AS t, count(*) FROM tenant;
DO $$ BEGIN
  BEGIN
    INSERT INTO site(id,tenant_id,code,name,timezone) VALUES ('10000000-0000-0000-0000-0000000000cc','00000000-0000-0000-0000-00000000000b','S2','{"en":"X"}','UTC');
    RAISE NOTICE 'ERROR: cross-tenant insert allowed';
  EXCEPTION WHEN others THEN RAISE NOTICE 'cross-tenant insert blocked: %', SQLERRM; END;
END $$;
RESET ROLE;
-- tables with tenant_id but no policy
SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
 WHERE n.nspname='public' AND c.relkind IN ('r','p') AND EXISTS (SELECT 1 FROM pg_attribute a WHERE a.attrelid=c.oid AND a.attname='tenant_id' AND NOT a.attisdropped)
 AND NOT EXISTS (SELECT 1 FROM pg_policy p WHERE p.polrelid=c.oid);
-- audit immutability
INSERT INTO audit_event(id,tenant_id,seq,actor_id,action,entity_type,entity_id,hash) VALUES (gen_random_uuid(),'00000000-0000-0000-0000-00000000000a',1,gen_random_uuid(),'x','t','1','\x00');
DO $$ BEGIN BEGIN UPDATE audit_event SET action='y'; RAISE NOTICE 'ERROR: audit update allowed'; EXCEPTION WHEN others THEN RAISE NOTICE 'audit update blocked: %', SQLERRM; END; END $$;
