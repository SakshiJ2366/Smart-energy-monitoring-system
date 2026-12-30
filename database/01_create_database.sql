-- 01: create the application login and the database.
--
-- "python -m src.setup_database" does the same job for you.
-- To run this file by hand, use psql as an administrator:
--   psql -h localhost -U postgres -v app_password=YOUR_PASSWORD -f database/01_create_database.sql
--
-- CREATE DATABASE has no "IF NOT EXISTS", so each statement is built only
-- when it is needed, and \gexec then runs it.

SELECT format('CREATE ROLE smart_energy_app LOGIN PASSWORD %L', :'app_password')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'smart_energy_app') \gexec

SELECT 'CREATE DATABASE smart_energy_db OWNER smart_energy_app'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'smart_energy_db') \gexec
