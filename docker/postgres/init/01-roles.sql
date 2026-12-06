-- Local development roles only. Replace credentials and role provisioning for deployed environments.
CREATE ROLE millos_app LOGIN PASSWORD 'millos_app_dev_only_change_me'
  NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
GRANT CONNECT ON DATABASE millos TO millos_app;
GRANT USAGE ON SCHEMA public TO millos_app;
ALTER DEFAULT PRIVILEGES FOR ROLE millos_admin IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO millos_app;
ALTER DEFAULT PRIVILEGES FOR ROLE millos_admin IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO millos_app;
