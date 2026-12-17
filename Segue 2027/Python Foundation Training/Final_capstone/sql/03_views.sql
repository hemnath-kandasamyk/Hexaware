/*
  Data Privacy and Consent Management System
  03_views.sql - views supporting reports R1-R3.
*/

USE privacy_consent_db;
GO

SET NOCOUNT ON;
GO

/* R1 support: consent rate per purpose. A purpose with no consent records is
   included with total 0 and rate 0. "Active" means status Active and the
   expiry date has not passed. */
CREATE VIEW dbo.vw_consent_rate_per_purpose
AS
SELECT
    pp.purpose_id,
    pp.purpose_name,
    COUNT(cr.consent_id) AS total_records,
    SUM(CASE
            WHEN cr.status = N'Active'
                 AND (cr.expiry_date IS NULL OR cr.expiry_date >= CAST(GETDATE() AS DATE))
            THEN 1 ELSE 0
        END) AS active_records,
    CAST(CASE
            WHEN COUNT(cr.consent_id) = 0 THEN 0
            ELSE ROUND(
                100.0 * SUM(CASE
                                WHEN cr.status = N'Active'
                                     AND (cr.expiry_date IS NULL
                                          OR cr.expiry_date >= CAST(GETDATE() AS DATE))
                                THEN 1 ELSE 0
                            END) / COUNT(cr.consent_id), 2)
         END AS DECIMAL(5, 2)) AS consent_rate_pct
FROM dbo.processing_purpose AS pp
LEFT JOIN dbo.consent_record AS cr ON cr.purpose_id = pp.purpose_id
GROUP BY pp.purpose_id, pp.purpose_name;
GO

/* R2 support: request deadline compliance. */
CREATE VIEW dbo.vw_request_deadline_summary
AS
SELECT
    COUNT(*) AS total_requests,
    SUM(CASE WHEN rr.status = N'Completed' THEN 1 ELSE 0 END) AS completed_requests,
    SUM(CASE WHEN rr.status = N'Completed'
                  AND rr.completed_on IS NOT NULL
                  AND rr.completed_on <= rr.due_date
             THEN 1 ELSE 0 END) AS completed_on_time,
    CAST(CASE
            WHEN COUNT(*) = 0 THEN 0
            ELSE ROUND(
                100.0 * SUM(CASE WHEN rr.status = N'Completed'
                                      AND rr.completed_on IS NOT NULL
                                      AND rr.completed_on <= rr.due_date
                                 THEN 1 ELSE 0 END) / COUNT(*), 2)
         END AS DECIMAL(5, 2)) AS compliance_rate_pct
FROM dbo.rights_request AS rr;
GO

/* R3 support: records whose computed retention end date is before today. */
CREATE VIEW dbo.vw_records_past_retention
AS
SELECT
    pr.principal_id,
    pr.full_name AS principal_name,
    dc.category_name,
    pp.purpose_name,
    cr.consent_date,
    rp.retention_days,
    DATEADD(DAY, rp.retention_days, cr.consent_date) AS retention_end_date,
    DATEDIFF(DAY, DATEADD(DAY, rp.retention_days, cr.consent_date),
             CAST(GETDATE() AS DATE)) AS days_overdue
FROM dbo.consent_record AS cr
JOIN dbo.data_principal AS pr        ON pr.principal_id = cr.principal_id
JOIN dbo.processing_purpose AS pp    ON pp.purpose_id = cr.purpose_id
JOIN dbo.purpose_data_category AS pdc ON pdc.purpose_id = cr.purpose_id
JOIN dbo.data_category AS dc         ON dc.category_id = pdc.category_id
JOIN dbo.retention_policy AS rp      ON rp.category_id = dc.category_id
WHERE DATEADD(DAY, rp.retention_days, cr.consent_date) < CAST(GETDATE() AS DATE);
GO

/* Convenience view used by the menu to show currently usable consents. */
CREATE VIEW dbo.vw_active_consents
AS
SELECT
    cr.consent_id,
    pr.principal_id,
    pr.full_name AS principal_name,
    pp.purpose_id,
    pp.purpose_name,
    cr.consent_date,
    cr.expiry_date
FROM dbo.consent_record AS cr
JOIN dbo.data_principal AS pr     ON pr.principal_id = cr.principal_id
JOIN dbo.processing_purpose AS pp ON pp.purpose_id = cr.purpose_id
WHERE cr.status = N'Active'
  AND (cr.expiry_date IS NULL OR cr.expiry_date >= CAST(GETDATE() AS DATE));
GO
