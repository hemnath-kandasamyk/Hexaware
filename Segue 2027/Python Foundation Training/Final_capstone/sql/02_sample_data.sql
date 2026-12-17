/*
  Data Privacy and Consent Management System
  02_sample_data.sql - sample data.

  At least 5 rows per master table and 20 consent rows. Dates are relative to
  the day the script is run, so the demo always has fresh, meaningful data:
    - active consents with future expiry dates
    - withdrawn consents with a withdrawal timestamp
    - expired consents
    - overdue open rights requests (for BR3 escalation)
    - records past their retention period (for FR5 / R3)
*/

USE privacy_consent_db;
GO

SET NOCOUNT ON;
GO

DECLARE @today DATE = CAST(GETDATE() AS DATE);

/* ------------------------------------------------------------ data principals */
SET IDENTITY_INSERT dbo.data_principal ON;
INSERT INTO dbo.data_principal (principal_id, full_name, email, phone, registered_on)
VALUES
    (1, N'Aarav Sharma',  N'aarav.sharma@example.com',  N'+91-9876543210', DATEADD(DAY, -400, @today)),
    (2, N'Diya Patel',    N'diya.patel@example.com',    N'+91-9876543211', DATEADD(DAY, -350, @today)),
    (3, N'Rohan Mehta',   N'rohan.mehta@example.com',   N'+91-9876543212', DATEADD(DAY, -300, @today)),
    (4, N'Ananya Iyer',   N'ananya.iyer@example.com',   N'+91-9876543213', DATEADD(DAY, -250, @today)),
    (5, N'Kabir Singh',   N'kabir.singh@example.com',   N'+91-9876543214', DATEADD(DAY, -200, @today));
SET IDENTITY_INSERT dbo.data_principal OFF;

/* -------------------------------------------------------- processing purposes */
SET IDENTITY_INSERT dbo.processing_purpose ON;
INSERT INTO dbo.processing_purpose (purpose_id, purpose_name, description)
VALUES
    (1, N'Marketing Communications', N'Promotional e-mail, SMS and personalised offers.'),
    (2, N'Account Administration',   N'Registration, billing and essential service notices.'),
    (3, N'Analytics and Research',   N'Product usage measurement and research.'),
    (4, N'Payment Processing',       N'Card, invoice and refund processing.'),
    (5, N'Healthcare Records',       N'Treatment history and care coordination.');
SET IDENTITY_INSERT dbo.processing_purpose OFF;

/* ------------------------------------------------------------- data categories */
SET IDENTITY_INSERT dbo.data_category ON;
INSERT INTO dbo.data_category (category_id, category_name, sensitivity)
VALUES
    (1, N'Contact Details',   N'Low'),
    (2, N'Financial Data',    N'High'),
    (3, N'Health Information',N'High'),
    (4, N'Usage Analytics',   N'Low'),
    (5, N'Identity Documents',N'Medium');
SET IDENTITY_INSERT dbo.data_category OFF;

/* ------------------------------------------------------ purpose <-> category */
INSERT INTO dbo.purpose_data_category (purpose_id, category_id)
VALUES
    (1, 1), (1, 4),          -- marketing uses contact details and usage analytics
    (2, 1), (2, 5),          -- account administration uses contact + identity
    (3, 4), (3, 1),          -- analytics uses usage analytics + contact details
    (4, 2), (4, 5),          -- payments use financial data + identity
    (5, 3), (5, 5);          -- healthcare uses health information + identity

/* ----------------------------------------------------------- retention policies */
SET IDENTITY_INSERT dbo.retention_policy ON;
INSERT INTO dbo.retention_policy (policy_id, category_id, retention_days, legal_hold, legal_basis)
VALUES
    (1, 1,  730, 1, N'Income Tax Act, 1961 - record retention'),
    (2, 2, 2555, 1, N'Companies Act, 2013 - financial records'),
    (3, 3, 3650, 1, N'Medical records retention requirement'),
    (4, 4,  180, 0, N'Internal analytics minimisation policy'),
    (5, 5, 1825, 1, N'Identity verification record retention');
SET IDENTITY_INSERT dbo.retention_policy OFF;

/* ------------------------------------------------------------- consent records
   consent_date is treated as the collection date for retention calculations. */
SET IDENTITY_INSERT dbo.consent_record ON;
INSERT INTO dbo.consent_record
    (consent_id, principal_id, purpose_id, consent_date, expiry_date, status, withdrawn_on)
VALUES
    (1,  1, 1, DATEADD(DAY, -100, @today), DATEADD(DAY,  265, @today), N'Active',    NULL),
    (2,  1, 2, DATEADD(DAY, -120, @today), DATEADD(DAY,  245, @today), N'Active',    NULL),
    (3,  1, 3, DATEADD(DAY,  -90, @today), DATEADD(DAY,  275, @today), N'Active',    NULL),
    (4,  1, 4, DATEADD(DAY, -130, @today), DATEADD(DAY,  235, @today), N'Withdrawn', DATEADD(DAY, -10, @today)),
    (5,  2, 1, DATEADD(DAY,  -80, @today), DATEADD(DAY,  285, @today), N'Active',    NULL),
    (6,  2, 2, DATEADD(DAY,  -60, @today), DATEADD(DAY,  305, @today), N'Active',    NULL),
    (7,  2, 5, DATEADD(DAY,  -60, @today), DATEADD(DAY,  305, @today), N'Active',    NULL),
    (8,  3, 1, DATEADD(DAY, -150, @today), DATEADD(DAY,  215, @today), N'Withdrawn', DATEADD(DAY, -30, @today)),
    (9,  3, 3, DATEADD(DAY,  -70, @today), DATEADD(DAY,  295, @today), N'Active',    NULL),
    (10, 3, 4, DATEADD(DAY,  -70, @today), DATEADD(DAY,  295, @today), N'Active',    NULL),
    (11, 4, 2, DATEADD(DAY, -200, @today), DATEADD(DAY,  165, @today), N'Active',    NULL),
    (12, 4, 4, DATEADD(DAY, -210, @today), DATEADD(DAY,  155, @today), N'Withdrawn', DATEADD(DAY, -60, @today)),
    (13, 4, 1, DATEADD(DAY,  -50, @today), DATEADD(DAY,  315, @today), N'Active',    NULL),
    (14, 5, 3, DATEADD(DAY, -500, @today), DATEADD(DAY, -135, @today), N'Expired',   NULL),
    (15, 5, 1, DATEADD(DAY,  -40, @today), DATEADD(DAY,  325, @today), N'Active',    NULL),
    (16, 5, 2, DATEADD(DAY, -100, @today), DATEADD(DAY,  265, @today), N'Active',    NULL),
    (17, 1, 5, DATEADD(DAY, -110, @today), DATEADD(DAY,  255, @today), N'Active',    NULL),
    (18, 2, 4, DATEADD(DAY,  -45, @today), DATEADD(DAY,  320, @today), N'Active',    NULL),
    (19, 4, 3, DATEADD(DAY, -400, @today), DATEADD(DAY,  -40, @today), N'Expired',   NULL),
    (20, 3, 2, DATEADD(DAY, -800, @today), DATEADD(DAY, -600, @today), N'Expired',   NULL);
SET IDENTITY_INSERT dbo.consent_record OFF;

/* -------------------------------------------------------------- rights requests */
SET IDENTITY_INSERT dbo.rights_request ON;
INSERT INTO dbo.rights_request
    (request_id, principal_id, request_type, request_date, due_date, status, completed_on, reason)
VALUES
    (1, 1, N'Access',  DATEADD(DAY,  -5, @today), DATEADD(DAY,  25, @today), N'Received',   NULL, NULL),
    (2, 2, N'Erasure', DATEADD(DAY, -40, @today), DATEADD(DAY, -10, @today), N'Received',   NULL, NULL),
    (3, 3, N'Access',  DATEADD(DAY, -50, @today), DATEADD(DAY, -20, @today), N'Completed',  DATEADD(DAY, -30, @today), NULL),
    (4, 4, N'Erasure', DATEADD(DAY, -35, @today), DATEADD(DAY,  -5, @today), N'Rejected',   DATEADD(DAY, -20, @today),
        N'Erasure refused: legal retention applies to Financial Data (Companies Act, 2013).'),
    (5, 5, N'Access',  DATEADD(DAY, -60, @today), DATEADD(DAY, -30, @today), N'Completed',  DATEADD(DAY, -10, @today), NULL),
    (6, 1, N'Erasure', DATEADD(DAY, -10, @today), DATEADD(DAY,  20, @today), N'InProgress', NULL, NULL),
    (7, 2, N'Access',  DATEADD(DAY,  -2, @today), DATEADD(DAY,  28, @today), N'Received',   NULL, NULL),
    (8, 3, N'Erasure', DATEADD(DAY, -100, @today), DATEADD(DAY, -70, @today), N'Rejected',  DATEADD(DAY, -90, @today),
        N'Erasure refused: legal retention applies to Health Information.');
SET IDENTITY_INSERT dbo.rights_request OFF;

PRINT 'Sample data inserted: 5 principals, 5 purposes, 5 categories, 10 links, 5 policies, 20 consents, 8 requests.';
GO
