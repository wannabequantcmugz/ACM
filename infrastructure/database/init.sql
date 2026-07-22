-- ACM Database Initialisation
-- Creates one schema per bounded context.
-- No cross-schema foreign keys. Ever.

CREATE SCHEMA IF NOT EXISTS observatory;
CREATE SCHEMA IF NOT EXISTS edgecore;
CREATE SCHEMA IF NOT EXISTS strategyforge;
CREATE SCHEMA IF NOT EXISTS allocation_engine;
CREATE SCHEMA IF NOT EXISTS helm;

-- Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
