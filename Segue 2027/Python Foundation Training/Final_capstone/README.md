# Data Privacy and Consent Management System

A database-backed, layered **console application** for recording personal data,
capturing and withdrawing consent, handling access/erasure requests inside a
30-day workflow, and finding records that have outlived their retention period.

Built from the capstone PRD for **DPDP Act / GDPR** style compliance using
**Python 3.13+**, **Microsoft SQL Server (T-SQL)** and **MongoDB**.

---

## 1. Highlights

| Area | What is implemented |
|---|---|
| FR1 | Register principals, purposes, categories; link purposes to categories; set retention policies |
| FR2 | Capture consent (one record per principal/purpose, reactivation) and withdraw immediately |
| FR3 | Permission check with the full BR1/BR2 decision table |
| FR4 | Access and erasure workflow, 30-day due date, escalation, BR4 legal-hold refusal with reason |
| FR5 | Retention end date computed as collection date + retention days |
| BR1-BR4 | Enforced in the service layer with custom exceptions |
| R1-R3 | Consent rate per purpose, deadline compliance, records past retention |
| Activity log | MongoDB insert/find/date-range/aggregate with a local JSONL fallback |
| Quality | 46 unit tests, layered packages, parameterised SQL, transactions, no hard-coded credentials |

The application has **two interchangeable service implementations** behind one
abstract interface:

1. `PrivacyServiceImpl` - **SQL Server** with T-SQL, `pyodbc` and transactions.
2. `InMemoryPrivacyServiceImpl` - a seeded, deterministic store used by the
   **unit tests** and by **offline demo mode** when SQL Server is unavailable.

Both implement the same business rules, so the demo and the tests exercise the
same behaviour as the database-backed application.

---

## 2. Architecture

```text
Presentation        main/MainModule          menu loop, input prompts, friendly errors
Business + DAO      dao/PrivacyService       abstract contract (abc.ABC)
                    dao/PrivacyServiceImpl   SQL Server + BR1-BR4 + transactions
                    dao/InMemory...          same rules, offline demo/tests
                    dao/ActivityLogDao       MongoDB insert / find / aggregate
Foundation          entity/                  private fields, constructors, properties
                    exception/               base + specific user-defined exceptions
                    util/                    property reader, DB/Mongo helpers, validation
Storage             SQL Server               privacy_consent_db
                    MongoDB                  privacy_consent_logs.activity_log
```

```mermaid
flowchart TB
    subgraph Presentation
        M[MainModule - menu loop, validation, exception handling]
    end
    subgraph Business and Data Access
        S[PrivacyService - abstract interface]
        I[PrivacyServiceImpl - SQL Server, BR1-BR4]
        D[InMemoryPrivacyServiceImpl - demo/tests]
        L[ActivityLogDao - MongoDB / file fallback]
    end
    subgraph Foundation
        E[entity]
        X[exception]
        U[util]
    end
    M --> S
    S --> I
    S --> D
    I --> E
    I --> X
    I --> U
    I --> L
    D --> E
    D --> X
    L --> MG[(MongoDB)]
    I --> SQL[(SQL Server)]
```

> Escalation is checked on demand (when option 9 runs and before the request
> list is updated) because a console app has no background scheduler
> (PRD assumption A3).

![Entity-Relationship Diagram](docs/er_diagram.png)

A Mermaid source and an ASCII version of the same diagram are in
`docs/er_diagram.md`.

---

## 3. Project structure

```text
Final_capstone/
├── README.md
├── PRD.md
├── requirements.txt
├── run.py                         # entry point
├── config/
│   ├── db.properties              # local settings (ignored by Git)
│   └── db.properties.example      # committed sample
├── sql/
│   ├── 00_create_database.sql
│   ├── 01_create_tables.sql
│   ├── 02_sample_data.sql
│   ├── 03_views.sql
│   └── 04_report_queries.sql
├── docs/
│   ├── er_diagram.md              # Mermaid + ASCII ER diagram
│   ├── er_diagram.png             # rendered ER diagram
│   └── screenshots/
├── entity/                        # 7 entities + report row objects
├── dao/                           # service contract, SQL impl, memory impl, activity log
├── exception/                     # PrivacyException + specific exceptions
├── util/                          # settings, connections, validators, formatting
├── main/                          # MainModule menu application
├── tests/                         # 46 unit tests
└── data/                          # activity log fallback at runtime
```

---

## 4. Prerequisites

| Requirement | Notes |
|---|---|
| Python 3.11+ | Developed against Python 3.13+ |
| Microsoft SQL Server | Express/Developer/Express LocalDB; any edition with T-SQL |
| ODBC Driver 18 for SQL Server | Required by `pyodbc` |
| MongoDB | Optional for running; required to demonstrate the primary activity log |
| `pyodbc`, `pymongo` | Installed from `requirements.txt` |

Install Python packages:

```powershell
python -m pip install -r requirements.txt
```

> The application still starts if MongoDB or `pymongo` is missing: activity
> documents are written to `data/activity_log.jsonl` and a warning is shown.
> If SQL Server is unreachable and `app.mode=auto`, it falls back to the
> in-memory demo store with a warning.

---

## 5. Quick start (no database required)

```powershell
python run.py
```

With the default `app.mode=auto` the app tries SQL Server and then falls back to
a **seeded in-memory demo store**. You can explore every feature, run the demo
scenarios, and see the reports immediately. Activity documents go to MongoDB if
available, otherwise to `data/activity_log.jsonl`.

To force the offline store without waiting for a database timeout:

```properties
app.mode=memory
```

---

## 6. Full SQL Server setup

### 6.1 Create the schema

Run the scripts **in order**. With Windows authentication:

```powershell
sqlcmd -S localhost -E -i sql/00_create_database.sql
sqlcmd -S localhost -E -d privacy_consent_db -i sql/01_create_tables.sql
sqlcmd -S localhost -E -d privacy_consent_db -i sql/02_sample_data.sql
sqlcmd -S localhost -E -d privacy_consent_db -i sql/03_views.sql
sqlcmd -S localhost -E -d privacy_consent_db -i sql/04_report_queries.sql
```

With SQL authentication:

```powershell
sqlcmd -S localhost -U sa -P "YOUR_PASSWORD" -i sql/00_create_database.sql
sqlcmd -S localhost -U sa -P "YOUR_PASSWORD" -d privacy_consent_db -i sql/01_create_tables.sql
sqlcmd -S localhost -U sa -P "YOUR_PASSWORD" -d privacy_consent_db -i sql/02_sample_data.sql
sqlcmd -S localhost -U sa -P "YOUR_PASSWORD" -d privacy_consent_db -i sql/03_views.sql
```

You can also open each file in SQL Server Management Studio / Azure Data Studio
and execute it. `01_create_tables.sql` is re-runnable and **drops existing
objects**, so do not run it against production data.

### 6.2 Configure `config/db.properties`

```properties
app.mode=auto

db.driver=ODBC Driver 18 for SQL Server
db.server=localhost
db.database=privacy_consent_db
db.integrated_security=false
db.user=sa
db.password=YOUR_PASSWORD
db.encrypt=yes
db.trust_server_certificate=yes

mongo.uri=mongodb://localhost:27017
mongo.database=privacy_consent_logs
```

- Set `db.integrated_security=true` to use your Windows account and ignore
  `db.user` / `db.password`.
- For a named instance use `db.server=localhost\SQLEXPRESS`.
- `config/db.properties` is listed in `.gitignore`; `db.properties.example` is
  the committed template.
- Every key can be overridden by an environment variable named
  `PRIVACY_<KEY>` with dots replaced by underscores, e.g.
  `PRIVACY_DB_PASSWORD`.

### 6.3 MongoDB

Local service (default port):

```properties
mongo.uri=mongodb://localhost:27017
mongo.database=privacy_consent_logs
```

Atlas example:

```properties
mongo.uri=mongodb+srv://user:password@cluster.example.mongodb.net/?retryWrites=true
mongo.database=privacy_consent_logs
```

The activity log is the `activity_log` collection. Each successful business
operation writes one document:

```json
{
  "operation": "WITHDRAW_CONSENT",
  "record_id": 12,
  "performed_by": "privacy.officer",
  "timestamp": "2026-12-14T11:30:00Z",
  "details": { "principal_id": 4, "purpose": "Marketing Communications" }
}
```

Menu option 14 shows counts per operation, recent documents, find-by-record and
find-by-date-range. If MongoDB is unavailable, the same operations are
available from the JSONL fallback file.

---

## 7. Run the application

```powershell
python run.py
```

To force a backend, set `app.mode=sqlserver` or `app.mode=memory` in
`config/db.properties`.

### Menu

```text
==== Data Privacy and Consent Management System ====
  1. Register data principal                (FR1)
  2. Register processing purpose            (FR1)
  3. Register data category                 (FR1)
  4. Link purpose to data category          (FR1)
  5. Capture consent                        (FR2)
  6. Withdraw consent                       (FR2)
  7. Check if processing is permitted       (FR3)
  8. Raise access / erasure request         (FR4)
  9. Update request status                  (FR4)
 10. Identify records past retention        (FR5)
 11. Report R1: Consent rate per purpose
 12. Report R2: Requests completed within deadline
 13. Report R3: Records past retention period
 14. Show activity log and counts
 15. View master data and rights requests
  0. Exit
```

Option 3 also asks for an optional retention period and legal-hold flag, so FR1
can be completed entirely from the menu. Option 9 automatically escalates
overdue open requests before asking for the next status.

---

## 8. Sample data

`02_sample_data.sql` and the in-memory seed use the same data:

- 5 data principals, 5 processing purposes, 5 data categories
- 10 purpose-to-category links
- 5 retention policies (4 with legal hold)
- **20 consent records**: active, withdrawn and expired
- 8 rights requests: open, overdue, completed on time, completed late, rejected

Expected results for the seeded data:

| Report | Expected |
|---|---|
| R1 Marketing | 5 records, 4 active, 80.00% |
| R1 Account Administration | 5 records, 4 active, 80.00% |
| R1 Analytics and Research | 4 records, 2 active, 50.00% |
| R1 Payment Processing | 4 records, 2 active, 50.00% |
| R1 Healthcare Records | 2 records, 2 active, 100.00% |
| R2 | 8 requests, 2 completed, 1 on time, 12.50% |
| R3 | 3 records past retention |

---

## 9. Demo scenarios (10 minutes)

### A1 - Withdrawal blocks processing immediately (BR2)

1. Choose **6. Withdraw consent**. Enter principal `1` and purpose `1`
   (Aarav Sharma / Marketing Communications).
2. Choose **7. Check if processing is permitted** with the same IDs.
   Expected: `Processing is NOT permitted ... withdrawn ... (BR2)`.
3. Restore the demo by choosing **5. Capture consent** for the same pair; the
   existing record is reactivated (no duplicate row).

### A2 - Erasure refused under a legal hold (BR4)

1. Choose **9. Update request status**. The seeded request `6` is an
   `InProgress` erasure request for Aarav Sharma.
2. Enter request `6`, then choose `Completed`.
3. Expected: `Erasure refused: a legal retention period applies to
   'Contact Details' (Income Tax Act, 1961 - record retention)`. The request is
   marked **Rejected** and the reason is stored. No personal data is erased.

### Optional

- Choose **11/12/13** to show R1-R3.
- Choose **14** to show activity counts and documents, then find by record ID
  or by date range.
- Choose **10** to show the seeded records past retention (Usage Analytics and
  Contact Details).

---

## 10. Business rules and reports

| Ref | Rule | Implementation |
|---|---|---|
| BR1 | Processing needs active, unexpired consent | `ensure_consent_valid` + `check_processing_permitted` |
| BR2 | Withdrawal is immediate | Status and timestamp updated in a transaction; FR3 refuses |
| BR3 | 30-day deadline, otherwise Escalated | Due date calculated; `escalate_overdue_requests`; overdue status changes raise `RequestOverdueException` |
| BR4 | Erasure refused under legal retention | Legal-hold lookup across the principal's categories; request set to Rejected with the reason; `ErasureRefusedException` |

| Ref | Report | Source |
|---|---|---|
| R1 | Consent rate per purpose | `vw_consent_rate_per_purpose` / `consent_rate_per_purpose()` |
| R2 | Requests completed within deadline | `vw_request_deadline_summary` / `requests_completed_on_time()` |
| R3 | Records past retention | `vw_records_past_retention` / `records_past_retention()` |

---

## 11. Testing

Run with either runner:

```powershell
python -m pytest tests -q
# or
python -m unittest discover -s tests -v
```

Current result: **46 tests passing**.

| File | Tests | Coverage |
|---|---|---|
| `test_business_rules.py` | 8 | TC01-TC04, each with allowed and rejected cases |
| `test_core_logic.py` | 9 | TC05, due dates, retention calculations, lifecycle, reactivation, expiry |
| `test_reports.py` | 5 | TC06, R1/R2/R3 expected values, seeded-dataset regression |
| `test_exceptions.py` | 9 | TC07, not-found and duplicate cases, exception payloads |
| `test_validation.py` | 10 | TC08, text/e-mail/date/choice validation, masking |
| `test_activity_log.py` | 5 | insert, find by record, date range, aggregation, malformed input |

The tests use the in-memory implementation and a frozen clock, so they are
deterministic and never touch the development database.

---

## 12. Assumptions

1. One consent record exists per principal and purpose; capturing consent again
   reactivates and updates the existing row.
2. The 30-day deadline counts calendar days from the request date.
3. A console app has no scheduler, so escalation runs on demand in option 9
   (and is available as `escalate_overdue_requests`).
4. Erasure means anonymising the principal's identifiers and withdrawing their
   consents. A retention policy with `legal_hold = 1` blocks erasure.
5. There is no login; the menu supports both the Privacy Officer and Customer
   tasks, as specified.
6. The consent date is used as the data collection date for retention
   calculations.
7. Active consents whose expiry date has passed are marked `Expired` at startup
   and when the permission check runs.
8. `Escalated` is an additional workflow status, as required by BR3.
9. In-memory mode is a demonstration and test double; SQL Server remains the
   primary persistence layer.

---

## 13. Security and privacy notes

- All SQL uses parameterised queries (`?` placeholders); no value is concatenated.
- Credentials live only in `config/db.properties` (ignored by Git) or environment
  variables. Nothing is hard-coded.
- Connections and cursors are closed in `finally` blocks.
- Multi-row operations (withdrawal, erasure, status changes, linking) use
  commit/rollback.
- The optional masking helpers (`mask_name`, `mask_email`, `mask_phone`) are in
  `util/validators.py` and have tests; reports show full names by default so the
  demo is readable.
- The JSONL activity fallback may contain personal identifiers. Protect or delete
  `data/activity_log.jsonl` before sharing the project.

---

## 14. Troubleshooting

| Symptom | Fix |
|---|---|
| `Can't open lib 'ODBC Driver 18 for SQL Server'` | Install Microsoft ODBC Driver 18 or change `db.driver` to your installed driver |
| `Login failed for user` | Check `db.user` / `db.password`, or set `db.integrated_security=true` |
| `Invalid object name 'data_principal'` | Run `01_create_tables.sql`, `02_sample_data.sql` and `03_views.sql` |
| App falls back to in-memory mode | SQL Server is unreachable or the schema is missing; the warning shows the reason. Set `app.mode=sqlserver` after fixing it |
| MongoDB warning / file log used | Install/start MongoDB or `pymongo`; the app intentionally continues with `data/activity_log.jsonl` |
| Port/instance issues | Use `db.server=localhost\SQLEXPRESS` and enable TCP/IP in SQL Server Configuration Manager |
| Unicode prompts look wrong in an old terminal | Use Windows Terminal / PowerShell with a UTF-8 capable font |

---

## 15. Deliverables checklist

- [x] ER diagram (`docs/er_diagram.png`, `docs/er_diagram.md`) covering all 7 entities
- [x] SQL scripts for tables, constraints, sample data, views and reports
- [x] Entity classes with private fields, constructors, getters and setters
- [x] Settings file, property reader, SQL connection class and MongoDB helper
- [x] Abstract service contract and two implementations
- [x] User-defined exceptions thrown and handled; menu never crashes
- [x] MongoDB activity log with insert, find, date-range and aggregation
- [x] Menu-driven `MainModule` covering FR1-FR5 and R1-R3
- [x] 46 unit tests passing
- [x] README with setup, scripts, run, demo and test instructions
- [x] Parameterised SQL, transactions, no hard-coded credentials

---

## 16. AI assistant disclosure

This capstone project was built with the help of an AI coding assistant
(**OpenCode / DeepSeek V4.1 Flash**) for code generation, SQL scripts and
documentation. The generated code was reviewed, run, and tested locally; all 46
unit tests pass. Any screenshots, demo narration and final submission checks
should be completed by the author before handing the project to the trainer.
