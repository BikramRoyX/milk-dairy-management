CREATE DATABASE IF NOT EXISTS milk_dairy CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE milk_dairy;
-- The SQLAlchemy models in models.py are the schema source of truth.
-- Create/update schema with: flask db init; flask db migrate; flask db upgrade.
-- This bootstrap schema file intentionally avoids a second, drifting DDL definition.
