/*
  Data Privacy and Consent Management System
  00_create_database.sql - optional: creates the database if it does not exist.

  Run order:
    00_create_database.sql (optional)
    01_create_tables.sql
    02_sample_data.sql
    03_views.sql
    04_report_queries.sql (read-only / demonstration)
*/

IF DB_ID(N'privacy_consent_db') IS NULL
BEGIN
    CREATE DATABASE privacy_consent_db;
END;
GO

USE privacy_consent_db;
GO
