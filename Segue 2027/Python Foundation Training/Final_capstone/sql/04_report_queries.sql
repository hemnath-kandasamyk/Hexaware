/*
  Data Privacy and Consent Management System
  04_report_queries.sql - report queries R1-R3 and demonstration queries.

  These queries do not change data. Run them from SSMS/Azure Data Studio after
  01, 02 and 03.
*/

USE privacy_consent_db;
GO

/* ------------------------------------------------------------------ REPORT R1
   Consent rate per purpose: active, unexpired consents / all consent records. */
SELECT
    purpose_id,
    purpose_name,
    total_records,
    active_records,
    consent_rate_pct
FROM dbo.vw_consent_rate_per_purpose
ORDER BY purpose_name;
GO

/* ------------------------------------------------------------------ REPORT R2
   Requests completed within the 30-day deadline. */
SELECT
    total_requests,
    completed_requests,
    completed_on_time,
    compliance_rate_pct
FROM dbo.vw_request_deadline_summary;
GO

/* ------------------------------------------------------------------ REPORT R3
   Records past their computed retention end date. */
SELECT
    principal_id,
    principal_name,
    category_name,
    purpose_name,
    consent_date,
    retention_days,
    retention_end_date,
    days_overdue
FROM dbo.vw_records_past_retention
ORDER BY days_overdue DESC, principal_id;
GO

/* ------------------------------------------------------- additional evidence */
-- Consent counts by status.
SELECT cr.status, COUNT(*) AS record_count
FROM dbo.consent_record AS cr
GROUP BY cr.status
ORDER BY cr.status;
GO

-- Requests by status, showing overdue open requests (BR3 candidates).
SELECT
    rr.status,
    COUNT(*) AS request_count,
    SUM(CASE WHEN rr.due_date < CAST(GETDATE() AS DATE)
                  AND rr.status IN (N'Received', N'InProgress')
             THEN 1 ELSE 0 END) AS overdue_open
FROM dbo.rights_request AS rr
GROUP BY rr.status
ORDER BY rr.status;
GO

-- Legal-hold policies that can block erasure (BR4).
SELECT dc.category_name, rp.retention_days, rp.legal_basis
FROM dbo.retention_policy AS rp
JOIN dbo.data_category AS dc ON dc.category_id = rp.category_id
WHERE rp.legal_hold = 1
ORDER BY dc.category_name;
GO

-- Join showing every purpose and the categories it uses (junction table demo).
SELECT pp.purpose_name, dc.category_name, dc.sensitivity
FROM dbo.processing_purpose AS pp
JOIN dbo.purpose_data_category AS pdc ON pdc.purpose_id = pp.purpose_id
JOIN dbo.data_category AS dc ON dc.category_id = pdc.category_id
ORDER BY pp.purpose_name, dc.category_name;
GO

/* ------------------------------------------------------- transaction evidence
   The application performs multi-table operations in transactions. The script
   below shows the same pattern: withdraw consent and raise an audit request in
   one unit of work. It commits only when both statements succeed.

   Uncomment to run. (The application itself is the primary evidence.)
*/
/*
BEGIN TRANSACTION;
BEGIN TRY
    DECLARE @consent_id INT;
    SELECT @consent_id = consent_id
    FROM dbo.consent_record
    WHERE principal_id = 1 AND purpose_id = 1;

    UPDATE dbo.consent_record
    SET status = N'Withdrawn', withdrawn_on = SYSDATETIME()
    WHERE consent_id = @consent_id;

    INSERT INTO dbo.rights_request
        (principal_id, request_type, request_date, due_date, status)
    VALUES
        (1, N'Access', CAST(GETDATE() AS DATE),
         DATEADD(DAY, 30, CAST(GETDATE() AS DATE)), N'Received');

    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
GO
*/

/* Rollback demonstration: run the block, inspect the row, then roll back. */
/*
BEGIN TRANSACTION;
UPDATE dbo.consent_record
SET status = N'Withdrawn', withdrawn_on = SYSDATETIME()
WHERE principal_id = 1 AND purpose_id = 1;

SELECT consent_id, principal_id, purpose_id, status, withdrawn_on
FROM dbo.consent_record
WHERE principal_id = 1 AND purpose_id = 1;

ROLLBACK TRANSACTION;
GO
*/
