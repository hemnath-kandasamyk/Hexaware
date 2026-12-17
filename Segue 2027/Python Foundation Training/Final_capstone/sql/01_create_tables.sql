/*
  Data Privacy and Consent Management System
  01_create_tables.sql - tables, keys, constraints and indexes (3NF).

  WARNING: this script drops the existing objects in the database so it can be
  re-run during development. Do not run it against production data.
*/

USE privacy_consent_db;
GO

SET NOCOUNT ON;
GO

/* ---------------------------------------------------------------- drop views */
IF OBJECT_ID(N'dbo.vw_records_past_retention', N'V') IS NOT NULL DROP VIEW dbo.vw_records_past_retention;
IF OBJECT_ID(N'dbo.vw_request_deadline_summary', N'V') IS NOT NULL DROP VIEW dbo.vw_request_deadline_summary;
IF OBJECT_ID(N'dbo.vw_consent_rate_per_purpose', N'V') IS NOT NULL DROP VIEW dbo.vw_consent_rate_per_purpose;
IF OBJECT_ID(N'dbo.vw_active_consents', N'V') IS NOT NULL DROP VIEW dbo.vw_active_consents;
GO

/* ---------------------------------------------------------------- drop tables */
IF OBJECT_ID(N'dbo.rights_request', N'U') IS NOT NULL DROP TABLE dbo.rights_request;
IF OBJECT_ID(N'dbo.consent_record', N'U') IS NOT NULL DROP TABLE dbo.consent_record;
IF OBJECT_ID(N'dbo.retention_policy', N'U') IS NOT NULL DROP TABLE dbo.retention_policy;
IF OBJECT_ID(N'dbo.purpose_data_category', N'U') IS NOT NULL DROP TABLE dbo.purpose_data_category;
IF OBJECT_ID(N'dbo.processing_purpose', N'U') IS NOT NULL DROP TABLE dbo.processing_purpose;
IF OBJECT_ID(N'dbo.data_category', N'U') IS NOT NULL DROP TABLE dbo.data_category;
IF OBJECT_ID(N'dbo.data_principal', N'U') IS NOT NULL DROP TABLE dbo.data_principal;
GO

/* ------------------------------------------------------------- master tables */
CREATE TABLE dbo.data_principal
(
    principal_id   INT            IDENTITY(1, 1) NOT NULL,
    full_name      NVARCHAR(120)  NOT NULL,
    email          NVARCHAR(200)  NOT NULL,
    phone          NVARCHAR(20)   NULL,
    registered_on  DATE           NOT NULL
        CONSTRAINT df_data_principal_registered_on DEFAULT (CAST(GETDATE() AS DATE)),
    CONSTRAINT pk_data_principal PRIMARY KEY (principal_id),
    CONSTRAINT uq_data_principal_email UNIQUE (email),
    CONSTRAINT ck_data_principal_name CHECK (LEN(LTRIM(RTRIM(full_name))) > 0)
);
GO

CREATE TABLE dbo.processing_purpose
(
    purpose_id    INT            IDENTITY(1, 1) NOT NULL,
    purpose_name  NVARCHAR(120)  NOT NULL,
    description   NVARCHAR(400)  NULL,
    CONSTRAINT pk_processing_purpose PRIMARY KEY (purpose_id),
    CONSTRAINT uq_processing_purpose_name UNIQUE (purpose_name),
    CONSTRAINT ck_processing_purpose_name CHECK (LEN(LTRIM(RTRIM(purpose_name))) > 0)
);
GO

CREATE TABLE dbo.data_category
(
    category_id    INT            IDENTITY(1, 1) NOT NULL,
    category_name  NVARCHAR(120)  NOT NULL,
    sensitivity    NVARCHAR(20)   NOT NULL
        CONSTRAINT df_data_category_sensitivity DEFAULT (N'Medium'),
    CONSTRAINT pk_data_category PRIMARY KEY (category_id),
    CONSTRAINT uq_data_category_name UNIQUE (category_name),
    CONSTRAINT ck_data_category_sensitivity CHECK (sensitivity IN (N'Low', N'Medium', N'High')),
    CONSTRAINT ck_data_category_name CHECK (LEN(LTRIM(RTRIM(category_name))) > 0)
);
GO

/* --------------------------------------------------------------- junction table */
CREATE TABLE dbo.purpose_data_category
(
    purpose_id   INT NOT NULL,
    category_id  INT NOT NULL,
    CONSTRAINT pk_purpose_data_category PRIMARY KEY (purpose_id, category_id),
    CONSTRAINT fk_pdc_purpose FOREIGN KEY (purpose_id)
        REFERENCES dbo.processing_purpose (purpose_id),
    CONSTRAINT fk_pdc_category FOREIGN KEY (category_id)
        REFERENCES dbo.data_category (category_id)
);
GO

CREATE TABLE dbo.retention_policy
(
    policy_id       INT           IDENTITY(1, 1) NOT NULL,
    category_id     INT           NOT NULL,
    retention_days  INT           NOT NULL,
    legal_hold      BIT           NOT NULL CONSTRAINT df_retention_legal_hold DEFAULT (0),
    legal_basis     NVARCHAR(200) NULL,
    CONSTRAINT pk_retention_policy PRIMARY KEY (policy_id),
    CONSTRAINT uq_retention_policy_category UNIQUE (category_id),
    CONSTRAINT fk_retention_category FOREIGN KEY (category_id)
        REFERENCES dbo.data_category (category_id),
    CONSTRAINT ck_retention_days CHECK (retention_days > 0)
);
GO

/* --------------------------------------------------------- transaction tables */
CREATE TABLE dbo.consent_record
(
    consent_id    INT           IDENTITY(1, 1) NOT NULL,
    principal_id  INT           NOT NULL,
    purpose_id    INT           NOT NULL,
    consent_date  DATE          NOT NULL,
    expiry_date   DATE          NULL,
    status        NVARCHAR(20)  NOT NULL
        CONSTRAINT df_consent_status DEFAULT (N'Active'),
    withdrawn_on  DATETIME2(0)  NULL,
    CONSTRAINT pk_consent_record PRIMARY KEY (consent_id),
    CONSTRAINT uq_consent_principal_purpose UNIQUE (principal_id, purpose_id),
    CONSTRAINT fk_consent_principal FOREIGN KEY (principal_id)
        REFERENCES dbo.data_principal (principal_id),
    CONSTRAINT fk_consent_purpose FOREIGN KEY (purpose_id)
        REFERENCES dbo.processing_purpose (purpose_id),
    CONSTRAINT ck_consent_status CHECK (status IN (N'Active', N'Withdrawn', N'Expired')),
    CONSTRAINT ck_consent_dates CHECK (expiry_date IS NULL OR expiry_date >= consent_date),
    CONSTRAINT ck_consent_withdrawn CHECK
        ((status = N'Withdrawn' AND withdrawn_on IS NOT NULL)
         OR (status <> N'Withdrawn' AND withdrawn_on IS NULL))
);
GO

CREATE TABLE dbo.rights_request
(
    request_id    INT           IDENTITY(1, 1) NOT NULL,
    principal_id  INT           NOT NULL,
    request_type  NVARCHAR(20)  NOT NULL,
    request_date  DATE          NOT NULL,
    due_date      DATE          NOT NULL,
    status        NVARCHAR(20)  NOT NULL
        CONSTRAINT df_rights_request_status DEFAULT (N'Received'),
    completed_on  DATE          NULL,
    reason        NVARCHAR(500) NULL,
    CONSTRAINT pk_rights_request PRIMARY KEY (request_id),
    CONSTRAINT fk_rights_principal FOREIGN KEY (principal_id)
        REFERENCES dbo.data_principal (principal_id),
    CONSTRAINT ck_rights_type CHECK (request_type IN (N'Access', N'Erasure')),
    CONSTRAINT ck_rights_status CHECK
        (status IN (N'Received', N'InProgress', N'Completed', N'Rejected', N'Escalated')),
    CONSTRAINT ck_rights_due CHECK (due_date >= request_date),
    CONSTRAINT ck_rights_completed CHECK (completed_on IS NULL OR completed_on >= request_date)
);
GO

/* -------------------------------------------------------------------- indexes */
CREATE INDEX ix_consent_status ON dbo.consent_record (status);
CREATE INDEX ix_consent_purpose ON dbo.consent_record (purpose_id);
CREATE INDEX ix_rights_status_due ON dbo.rights_request (status, due_date);
CREATE INDEX ix_rights_principal ON dbo.rights_request (principal_id);
GO
