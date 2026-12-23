-- Read-only role used by the agent's SQL tools (docs/decisions/0006).
CREATE ROLE druginfo_ro WITH LOGIN PASSWORD 'druginfo_ro';
ALTER ROLE druginfo_ro SET default_transaction_read_only = on;

GRANT CONNECT ON DATABASE drug_info TO druginfo_ro;
GRANT USAGE ON SCHEMA public TO druginfo_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO druginfo_ro;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO druginfo_ro;

-- Handoff role used only to insert approved pharmacist requests (docs/decisions/0006).
CREATE ROLE druginfo_handoff WITH LOGIN PASSWORD 'druginfo_handoff';
GRANT CONNECT ON DATABASE drug_info TO druginfo_handoff;
GRANT USAGE ON SCHEMA public TO druginfo_handoff;
