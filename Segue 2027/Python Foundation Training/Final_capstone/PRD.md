# Product Requirements Document (PRD)

## Data Privacy and Consent Management System

| | |
|---|---|
| **Document type** | Product Requirements Document |
| **Product** | Data Privacy and Consent Management System (console application) |
| **Source** | Final Capstone problem statement |
| **Domain** | Compliance / Legal Tech (DPDP Act, GDPR) |
| **Technology stack** | Python 3.13 + Microsoft SQL Server (T-SQL) + MongoDB |
| **Delivery** | 3 sprints, 10 working days |
| **Status** | Draft v1.0 |

> Sections marked **(Proposed)** are design suggestions made in this PRD. The problem statement leaves them to the developer (for example the exact schema), so adjust them as needed.

---

## Table of Contents

1. [Overview](#1-overview)
2. [Goals and Non-Goals](#2-goals-and-non-goals)
3. [Users and Actors](#3-users-and-actors)
4. [System Workflow](#4-system-workflow)
5. [Functional Requirements](#5-functional-requirements)
6. [Business Rules](#6-business-rules)
7. [Reports](#7-reports)
8. [Database Design](#8-database-design)
9. [Folder Structure](#9-folder-structure)
10. [Application Architecture](#10-application-architecture)
11. [Console Menu Design](#11-console-menu-design)
12. [Exception Handling and Validation](#12-exception-handling-and-validation)
13. [Technology Stack (Python)](#13-technology-stack-python)
14. [Non-Functional Requirements](#14-non-functional-requirements)
15. [Testing Strategy](#15-testing-strategy)
16. [Sprint Plan and Milestones](#16-sprint-plan-and-milestones)
17. [Evaluation Criteria](#17-evaluation-criteria)
18. [Requirements Traceability](#18-requirements-traceability)
19. [Assumptions, Risks and Open Questions](#19-assumptions-risks-and-open-questions)
20. [Glossary](#20-glossary)

---

## 1. Overview

### 1.1 Problem

Organisations must prove that they have consent to process personal data and must answer data-subject requests on time. Today, consent is tracked in spreadsheets, so it is hard to audit, withdrawals are noticed late, deadlines are missed and nobody systematically checks retention.

### 1.2 Product Vision

A database-backed, layered console application in which a company records the personal data it holds, collects consent for each processing purpose, handles access and erasure requests through a workflow, and identifies data that has outlived its retention period.

### 1.3 Current State vs Target State

| Aspect | Today (spreadsheets) | Target system |
|---|---|---|
| Consent records | Scattered, hard to prove | One consent record per principal and purpose in a relational database |
| Withdrawal | Noticed late | Takes effect immediately and blocks processing (BR2) |
| Access / erasure requests | Tracked by hand | Workflow with a 30-day due date and automatic escalation (BR3) |
| Retention | No systematic check | Records past retention are identified (FR5, R3) |
| Reporting | Manual counting | SQL reports R1-R3 from the menu |

---

## 2. Goals and Non-Goals

### 2.1 Goals

- G1. Maintain a normalised (3NF) schema that stores principals, purposes, data categories, consent, rights requests and retention policies.
- G2. Enforce business rules BR1-BR4, with violations raised as user-defined exceptions.
- G3. Provide a menu-driven console app covering every functional requirement (FR1-FR5) and every report (R1-R3).
- G4. Use parameterised SQL only, with credentials kept in a settings file.
- G5. Ship at least 15 passing unit tests and a README with setup and run steps.

### 2.2 Non-Goals

- No GUI, web page or REST API.
- No real authentication or authorisation layer (users are selected through the menu).
- No integration with external consent management platforms.

### 2.3 Optional Extra

- Mask personal data when printing reports. Attempt only after everything else works.

---

## 3. Users and Actors

| Actor | Description | Main interactions |
|---|---|---|
| **Customer (data principal)** | Person whose personal data is processed | Gives consent, withdraws consent, raises access and erasure requests |
| **Privacy Officer** | Compliance owner in the organisation | Registers principals, purposes and categories; processes rights requests; checks retention; runs reports |

---

## 4. System Workflow

### 4.1 End-to-End Flow

```mermaid
flowchart TD
    A[Privacy Officer registers purposes and data categories - FR1] --> B[Register data principal - FR1]
    B --> C[Customer gives consent for a purpose - FR2]
    C --> D{Processing request for a purpose - FR3}
    D -->|Active, unexpired consent| E[Processing permitted]
    D -->|No consent / withdrawn / expired| F[Processing refused - BR1 exception]
    C --> G[Customer withdraws consent - FR2]
    G --> H[Consent status = Withdrawn immediately - BR2]
    H --> D
    B --> I[Customer raises access or erasure request - FR4]
    I --> J[Request workflow]
    J --> K[Retention check - FR5]
    K --> L[Reports R1-R3]
```

### 4.2 Consent Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Active: Capture consent (FR2)
    Active --> Withdrawn: Withdraw consent (BR2)
    Active --> Expired: Expiry date passes
    Withdrawn --> Active: Fresh consent captured
    Expired --> Active: Fresh consent captured
```

### 4.3 Rights Request Lifecycle

A rights request moves through **Received, InProgress, Completed and Rejected**. A request not completed within 30 days is marked **Escalated** (BR3).

```mermaid
stateDiagram-v2
    [*] --> Received: Request raised, due date = received date + 30 days
    Received --> InProgress: Privacy Officer starts work
    InProgress --> Completed: Request fulfilled within 30 days
    InProgress --> Rejected: Not allowed (for example erasure under retention - BR4)
    Received --> Rejected: Not allowed
    Received --> Escalated: 30 days passed (BR3)
    InProgress --> Escalated: 30 days passed (BR3)
    Completed --> [*]
    Rejected --> [*]
    Escalated --> Completed: Late completion
```

> Escalated is required by BR3 but is not in the four lifecycle statuses listed for the workflow. This PRD treats it as an additional status.

### 4.4 Erasure Request Decision Flow

```mermaid
flowchart TD
    A[Erasure request received] --> B{Legal retention period applies? - BR4}
    B -->|Yes| C[Reject request]
    C --> D[Record reason]
    B -->|No| E[Mark InProgress]
    E --> F[Erase / anonymise data]
    F --> G[Mark Completed]
    G --> H[Write activity log in MongoDB]
    D --> H
```

### 4.5 Request Flow Inside the Layers

```mermaid
sequenceDiagram
    participant U as User (console)
    participant M as MainModule
    participant S as Service implementation (dao)
    participant DB as SQL database
    participant L as MongoDB activity log
    U->>M: Choose menu option, enter data
    M->>M: Validate input
    M->>S: Call service method
    S->>S: Check business rules
    S->>DB: Parameterised query / transaction
    DB-->>S: Result
    S->>L: Insert activity document
    S-->>M: Result or user-defined exception
    M-->>U: Friendly message
```

### 4.6 Sprint Workflow

```mermaid
flowchart LR
    S1[Sprint 1 Days 1-3 Database and domain model] --> S2[Sprint 2 Days 4-7 Data access and business logic]
    S2 --> S3[Sprint 3 Days 8-10 Application, testing and delivery]
    S1 -.demo and feedback.-> S2
    S2 -.demo and feedback.-> S3
```

---

## 5. Functional Requirements

Each requirement lists its purpose, inputs, processing, output, rules and errors. Menu numbers refer to Section 11.

### FR1: Register Data Principals, Purposes and Data Categories

| | |
|---|---|
| **Purpose** | Create the master data everything else depends on |
| **Actor** | Privacy Officer |
| **Inputs** | Principal: name, email, phone (Proposed). Purpose: name, description. Category: name, sensitivity (Proposed). Purpose to category links. Retention period per category or purpose |
| **Processing** | Validate input; insert rows through parameterised SQL; link each purpose to the data categories it uses through the junction table |
| **Output** | Confirmation with the generated ID |
| **Business rules** | Names must be non-empty; email must be unique (Proposed) |
| **Errors** | Invalid or empty input; duplicate record; record not found when linking |
| **Tables used** | `data_principal`, `processing_purpose`, `data_category`, `purpose_data_category`, `retention_policy` |

**Acceptance criteria**

- A principal, a purpose and a category can each be added from the menu.
- A purpose can be linked to one or more categories, and the links can be listed.
- Empty or invalid input is rejected with a clear message and the menu continues.

### FR2: Capture and Withdraw Consent

| | |
|---|---|
| **Purpose** | Record exactly what each principal agreed to, and when they changed their mind |
| **Actor** | Customer (data principal), entered by the Privacy Officer in this console app |
| **Inputs** | Principal ID, purpose ID, consent date, expiry date |
| **Processing (capture)** | Verify principal and purpose exist; insert a consent record with status Active, or reactivate a previous one |
| **Processing (withdraw)** | Find the active consent; set status to Withdrawn and store the withdrawal date, **inside a transaction** |
| **Output** | Confirmation; the new status |
| **Business rules** | BR2: withdrawal takes effect immediately |
| **Errors** | Principal or purpose not found; consent already withdrawn; expiry before consent date |
| **Tables used** | `consent_record` (the junction between principals and purposes) |

**Acceptance criteria**

- One consent record exists per principal-and-purpose pair.
- After withdrawal, FR3 refuses processing straight away.
- Withdrawal records the date and time.

### FR3: Check Whether Processing Is Permitted

| | |
|---|---|
| **Purpose** | Answer "may we process this person's data for this purpose right now?" |
| **Actor** | Privacy Officer |
| **Inputs** | Principal ID, purpose ID |
| **Processing** | Look up the consent record; permitted only if status is Active **and** the expiry date has not passed |
| **Output** | Permitted, or refused with the reason (no consent, withdrawn, expired) |
| **Business rules** | BR1, BR2 |
| **Errors** | Principal or purpose not found; consent not valid (a user-defined exception) |
| **Tables used** | `consent_record` |

**Decision table**

| Consent exists | Status | Expiry passed | Result |
|---|---|---|---|
| No | n/a | n/a | Refused: no consent |
| Yes | Withdrawn | n/a | Refused: consent withdrawn |
| Yes | Active | Yes | Refused: consent expired |
| Yes | Active | No | **Permitted** |

### FR4: Handle Access and Erasure Requests Through a Workflow

| | |
|---|---|
| **Purpose** | Let principals exercise their rights, and make sure each request is answered on time |
| **Actor** | Customer raises the request; Privacy Officer processes it |
| **Inputs** | Principal ID, request type (Access or Erasure), request date; later the new status and a reason where needed |
| **Processing** | Create the request with status Received and due date = request date + 30 days; move it through the lifecycle; on erasure, check retention first; on any request past its due date, mark it Escalated |
| **Output** | Request ID, current status, due date, reason where refused |
| **Business rules** | BR3 (30-day deadline and escalation), BR4 (erasure refused under legal retention, reason recorded) |
| **Errors** | Request not found; invalid status transition; erasure refused (a user-defined exception carrying the reason) |
| **Tables used** | `rights_request`, `retention_policy`, `data_principal` |

**Allowed transitions**

| From | To |
|---|---|
| Received | InProgress, Rejected, Escalated |
| InProgress | Completed, Rejected, Escalated |
| Escalated | Completed |
| Completed, Rejected | none (final) |

**Acceptance criteria**

- The due date is calculated automatically (30 days).
- An erasure request for data under legal retention is rejected and the reason is stored (demo scenario A2).
- Overdue open requests are marked Escalated.

### FR5: Identify Records Past Their Retention Period

| | |
|---|---|
| **Purpose** | Find data that should no longer be held |
| **Actor** | Privacy Officer |
| **Inputs** | None (uses today's date); optional category filter |
| **Processing** | Compute the retention end date = collection date + retention period; list records whose end date is before today |
| **Output** | List of records with principal, category, retention end date and days overdue |
| **Business rules** | Retention end date calculation (core logic) |
| **Errors** | No retention policy defined for a category (reported clearly, not a crash) |
| **Tables used** | `retention_policy`, `data_category`, `data_principal` / `consent_record` |

**Acceptance criteria**

- The retention end date is calculated, not typed in by hand.
- The result matches report R3 for the sample data.

---

## 6. Business Rules

| Ref | Rule | Enforced in | Suggested exception | Tested by |
|---|---|---|---|---|
| BR1 | Processing is allowed only with active, unexpired consent for that purpose | FR3 | `ConsentNotValidException` | TC01 |
| BR2 | Withdrawal of consent takes effect immediately | FR2, FR3 | `ConsentWithdrawnException` | TC02 |
| BR3 | A rights request must be completed within 30 days, otherwise it is marked Escalated | FR4 | `RequestOverdueException` | TC03 |
| BR4 | Erasure is refused where a legal retention period applies, and the reason is recorded | FR4, FR5 | `ErasureRefusedException` | TC04 |

---

## 7. Reports

Written in SQL with joins, grouping and aggregation, and shown through the menu.

| Ref | Report | Logic (Proposed) |
|---|---|---|
| R1 | Consent rate per purpose | Per purpose: active consents divided by total consent records, as a percentage. Use a view |
| R2 | Requests completed within the deadline | Count of requests with status Completed and completion date on or before due date, against all requests |
| R3 | Records past their retention period | Records where the retention end date is earlier than today |

Example for R1:

```sql
SELECT p.purpose_name,
       COUNT(*) AS total_records,
       SUM(CASE WHEN c.status = 'Active' THEN 1 ELSE 0 END) AS active_records,
       ROUND(100.0 * SUM(CASE WHEN c.status = 'Active' THEN 1 ELSE 0 END) / COUNT(*), 2) AS consent_rate_pct
FROM processing_purpose p
JOIN consent_record c ON c.purpose_id = p.purpose_id
GROUP BY p.purpose_name;
```

---

## 8. Database Design

The problem statement lists seven entities and leaves attributes, keys and relationships to the developer. The design below is a **(Proposed)** starting point in third normal form.

### 8.1 Entity Relationship Diagram (Proposed)

```mermaid
erDiagram
    DATA_PRINCIPAL ||--o{ CONSENT_RECORD : gives
    PROCESSING_PURPOSE ||--o{ CONSENT_RECORD : covers
    DATA_PRINCIPAL ||--o{ RIGHTS_REQUEST : raises
    PROCESSING_PURPOSE ||--o{ PURPOSE_DATA_CATEGORY : uses
    DATA_CATEGORY ||--o{ PURPOSE_DATA_CATEGORY : "used by"
    DATA_CATEGORY ||--o| RETENTION_POLICY : "governed by"

    DATA_PRINCIPAL {
        int principal_id PK
        string full_name
        string email UK
        string phone
        date registered_on
    }
    PROCESSING_PURPOSE {
        int purpose_id PK
        string purpose_name UK
        string description
    }
    DATA_CATEGORY {
        int category_id PK
        string category_name UK
        string sensitivity
    }
    PURPOSE_DATA_CATEGORY {
        int purpose_id PK, FK
        int category_id PK, FK
    }
    CONSENT_RECORD {
        int consent_id PK
        int principal_id FK
        int purpose_id FK
        date consent_date
        date expiry_date
        string status
        date withdrawn_on
    }
    RIGHTS_REQUEST {
        int request_id PK
        int principal_id FK
        string request_type
        date request_date
        date due_date
        string status
        date completed_on
        string reason
    }
    RETENTION_POLICY {
        int policy_id PK
        int category_id FK
        int retention_days
        boolean legal_hold
        string legal_basis
    }
```

### 8.2 Relationships

| Relationship | Type | Implementation |
|---|---|---|
| Data principal and processing purpose | Many-to-many | Through `consent_record`; unique on (principal_id, purpose_id) |
| Processing purpose and data category | Many-to-many | Junction table `purpose_data_category` |
| Data principal to rights request | One-to-many | Foreign key `principal_id` |
| Data category to retention policy | One-to-one or one-to-many | Foreign key `category_id` |

### 8.3 Database Requirements Checklist

| Area | Minimum expectation |
|---|---|
| Tables | At least 6, including at least one junction table; all 7 entities represented |
| Normalisation | Third normal form, with an ER diagram |
| Constraints | Primary keys, foreign keys, UNIQUE and NOT NULL where the rules need them |
| Sample data | At least 5 rows per master table and at least 15 rows in the main transaction table |
| View | At least one SQL view supporting a report |
| Transaction | At least one operation changing several tables with commit and rollback |
| Scripts | Separate scripts for tables, sample data and report queries, in T-SQL (SQL Server) |

### 8.4 MongoDB Activity Log

Every successful business operation writes one document.

```json
{
  "operation": "WITHDRAW_CONSENT",
  "record_id": 12,
  "performed_by": "privacy.officer",
  "timestamp": "2026-12-14T11:30:00Z",
  "details": { "principal_id": 4, "purpose": "Marketing" }
}
```

| Capability | Requirement |
|---|---|
| Insert | One document per successful operation |
| Find | By record ID and by date range |
| Aggregate | Count of documents per operation type |
| Menu | An option that shows the log and the counts |
| Config | MongoDB URI and database name in the settings file only |

---

## 9. Folder Structure

The project follows a layered structure. Entity classes hold no business logic. Every package folder contains an `__init__.py` file so the modules can be imported.

| Layer | Purpose |
|---|---|
| `entity` | Entity classes with private variables, default and parameterised constructors, getters and setters |
| `dao` | Service interface and its implementation (database access); MongoDB activity-log class |
| `exception` | Base exception and specific user-defined exceptions |
| `util` | Property reader and database connection and MongoDB helper |
| `main` | `MainModule`: menu-driven console application |
| `tests` | Unit tests |

### 9.1 Project Tree

```
privacy-consent-system/
├── README.md
├── PRD.md
├── requirements.txt
├── config/
│   └── db.properties            # SQL Server + MongoDB settings (never commit real credentials)
├── sql/
│   ├── 01_create_tables.sql
│   ├── 02_sample_data.sql
│   ├── 03_views.sql
│   └── 04_report_queries.sql
├── docs/
│   ├── er_diagram.png
│   └── screenshots/
├── entity/
│   ├── __init__.py
│   ├── data_principal.py
│   ├── processing_purpose.py
│   ├── data_category.py
│   ├── purpose_data_category.py
│   ├── consent_record.py
│   ├── rights_request.py
│   └── retention_policy.py
├── dao/
│   ├── __init__.py
│   ├── privacy_service.py         # abstract base class (abc.ABC)
│   ├── privacy_service_impl.py    # parameterised SQL + business rules
│   └── activity_log_dao.py        # MongoDB insert / find / aggregate
├── exception/
│   ├── __init__.py
│   ├── privacy_exception.py       # base exception
│   ├── consent_not_valid_exception.py
│   ├── consent_withdrawn_exception.py
│   ├── request_overdue_exception.py
│   ├── erasure_refused_exception.py
│   └── record_not_found_exception.py
├── util/
│   ├── __init__.py
│   ├── property_reader.py
│   ├── db_connection.py
│   └── mongo_helper.py
├── main/
│   ├── __init__.py
│   └── main_module.py             # MainModule, menu loop
└── tests/
    ├── __init__.py
    ├── test_business_rules.py     # TC01-TC04
    ├── test_core_logic.py         # TC05
    ├── test_reports.py            # TC06
    ├── test_exceptions.py         # TC07
    └── test_validation.py         # TC08
```

---

## 10. Application Architecture

```mermaid
flowchart TB
    subgraph Presentation
        M[main: MainModule - menu loop, input validation, exception handling]
    end
    subgraph Business and Data Access
        S[dao: service interface]
        I[dao: service implementation - business rules BR1-BR4]
        L[dao: activity log - MongoDB]
    end
    subgraph Foundation
        E[entity: model classes]
        X[exception: user-defined exceptions]
        U[util: property reader, connection class, Mongo helper]
    end
    subgraph Storage
        SQL[(SQL database)]
        MG[(MongoDB)]
    end
    M --> S
    S --> I
    I --> E
    I --> X
    I --> U
    I --> L
    U --> SQL
    L --> MG
    I --> SQL
```

### 10.1 Design Rules

- Entities have private fields, a default constructor, a parameterised constructor and getters and setters (`_` prefixed attributes with `@property`).
- The service interface (abstract base class using `abc.ABC`) declares one operation per functional requirement, and the implementation lives beside it in `dao`.
- The implementation holds a class-level connection obtained from the connection class.
- All SQL is parameterised. Connections and statements are closed after use.
- Business rules are checked in the implementation; a broken rule throws the matching exception; the main module handles every exception.
- Credentials live only in the settings file.
- Money values (if any are added) must use the exact decimal type, never floating point.

### 10.2 Suggested Service Operations (Proposed)

| Operation | Supports |
|---|---|
| `add_principal`, `add_purpose`, `add_category`, `link_purpose_category`, `set_retention_policy` | FR1 |
| `capture_consent`, `withdraw_consent` | FR2 |
| `check_processing_permitted` | FR3 |
| `raise_request`, `update_request_status`, `escalate_overdue_requests`, `process_erasure` | FR4 |
| `find_records_past_retention` | FR5 |
| `consent_rate_per_purpose`, `requests_completed_on_time`, `records_past_retention` | R1-R3 |
| `show_activity_log`, `count_by_operation` | MongoDB menu option |

---

## 11. Console Menu Design

The menu runs in a loop until the user chooses Exit. It must never crash; invalid input, missing records and broken rules all produce friendly messages.

```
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
 0. Exit
Enter choice:
```

```mermaid
flowchart TD
    A[Start] --> B[Show menu]
    B --> C[Read choice]
    C --> D{Valid number?}
    D -->|No| E[Friendly error]
    E --> B
    D -->|0| F[Exit]
    D -->|1-14| G[Read and validate input]
    G -->|Invalid| E
    G -->|Valid| H[Call service]
    H -->|Exception| I[Show friendly message]
    H -->|Success| J[Show result]
    I --> B
    J --> B
```

---

## 12. Exception Handling and Validation

### 12.1 Exception Hierarchy (Proposed)

```
PrivacyException                       (base)
├── ConsentNotValidException           BR1
├── ConsentWithdrawnException          BR2
├── RequestOverdueException            BR3
├── ErasureRefusedException            BR4 (carries the reason)
└── RecordNotFoundException            unknown IDs
```

The project needs a base exception and at least four specific ones for the business rules and not-found cases.

### 12.2 Input Validation

| Input | Check |
|---|---|
| Menu choice | Numeric and within the range |
| IDs | Numeric, positive, record must exist |
| Dates | Valid format; expiry not before consent date |
| Text | Not empty; length limits |
| Request type / status | One of the allowed values |

---

## 13. Technology Stack (Python)

| Requirement | Choice |
|---|---|
| Application type | Console application |
| Language version | Python 3.13 |
| Suggested IDE | VS Code / PyCharm |
| Database | Microsoft SQL Server and MongoDB |
| SQL dialect | T-SQL |
| Database connectivity | `pyodbc` (SQL Server) and `pymongo` (MongoDB) |
| Connection settings file | `db.properties` or `config.ini` (include the MongoDB URI and database name) |
| Service contract | Abstract base class (`abc.ABC`) |
| Collections for results | `list[T]` |
| Money values | `decimal.Decimal` (never float) |
| User-defined exceptions | `class ...(Exception)` |
| Unit testing | `unittest` or `pytest` |
| Naming convention | `snake_case` for functions and variables, `PascalCase` for classes |

---

## 14. Non-Functional Requirements

| Category | Requirement |
|---|---|
| Security | Parameterised queries only; no hard-coded credentials; settings file excluded from version control |
| Reliability | The menu never crashes; multi-table operations use transactions with commit and rollback |
| Maintainability | Layered structure; Python naming conventions (PEP 8); no duplicated code; connections closed after use |
| Usability | Clear prompts and friendly error messages; a menu option for every function |
| Data integrity | Keys, UNIQUE and NOT NULL constraints enforced in the database |
| Testability | Tests run against a separate test database or clean up their rows so they can run in any order |
| Documentation | README with setup, scripts, run and test instructions, screenshots and assumptions; mention any AI assistant used |
| Privacy (optional) | Mask personal data when printing reports |

---

## 15. Testing Strategy

At least **15** test cases. Use `unittest` or `pytest`.

| ID | Area | Scenario |
|---|---|---|
| TC01 | Business rule | BR1: one allowed case and one rejected case with the exception |
| TC02 | Business rule | BR2: one allowed case and one rejected case with the exception |
| TC03 | Business rule | BR3: one allowed case and one rejected case with the exception |
| TC04 | Business rule | BR4: one allowed case and one rejected case with the exception |
| TC05 | Core logic | Lifecycle changes and the calculation, with at least two sets of values |
| TC06 | Reports | R1-R3 return the expected result for the sample data |
| TC07 | Exceptions | A non-existent ID raises the not-found exception |
| TC08 | Validation | Empty or invalid input is rejected |

Because TC01-TC04 each cover an allowed and a rejected case, the eight scenarios already yield about 12 test methods. Add further cases (for example date edge cases and status transitions) to reach 15 or more.

### Demo Scenarios

| ID | Scenario |
|---|---|
| A1 | After consent for marketing is withdrawn, the permission check for marketing fails |
| A2 | An erasure request for data under legal retention is refused with a reason |

---

## 16. Sprint Plan and Milestones

### Sprint 1: Database and Domain Model (Days 1-3)

| Ref | Outcome | Evidence |
|---|---|---|
| S1-O1 | Git repository and project with the entity, dao, exception, util, main and tests layers | Repository link |
| S1-O2 | ER diagram covering all 7 entities and relationships | ER diagram |
| S1-O3 | SQL scripts for tables, keys, constraints and sample data | Scripts run successfully |
| S1-O4 | SQL queries for reports R1-R3 | Query script |
| S1-O5 | Entity classes with private variables, constructors, getters and setters | Entity code; tag `sprint-1` |

### Sprint 2: Data Access and Business Logic (Days 4-7)

| Ref | Outcome | Evidence |
|---|---|---|
| S2-O1 | Settings file, property reader and connection class; connection verified (SQL Server and MongoDB) | Successful connection |
| S2-O2 | Service interface covering all functional requirements | Interface code |
| S2-O3 | Custom exceptions for business rules and not-found cases | Exception layer code |
| S2-O4 | Service implementation for FR1-FR5 with parameterised queries and BR1-BR4 enforced | Each operation demonstrated |
| S2-O5 | Code review: naming, closing connections, removing duplicates | Review notes; tag `sprint-2` |

### Sprint 3: Application, Testing and Delivery (Days 8-10)

| Ref | Outcome | Evidence |
|---|---|---|
| S3-O1 | Loop-driven console menu with an option for every function and an Exit option | Working MainModule |
| S3-O2 | Input validation and exception handling; the menu never crashes | Run with invalid input |
| S3-O3 | At least 15 unit tests passing | Test report |
| S3-O4 | README with setup, database scripts, how to run the app and tests, and screenshots | README |
| S3-O5 | Final submission and 10-minute demo | Zip or GitHub link; tag `sprint-3` |

### Ceremonies

- Daily stand-up (15 minutes): finished, next, blockers.
- Task board with To Do, In Progress and Done columns.
- Sprint review: demo to the trainer at the end of each sprint.
- Retrospective (10 minutes): one thing to keep, one to improve.

---

## 17. Evaluation Criteria

| Criterion | Marks | What the trainer looks for |
|---|---|---|
| Database design | 15 | ER diagram, normalisation, keys and constraints, sample data, view and transaction (also the MongoDB activity log) |
| Object-oriented design and layers | 20 | Layered structure, encapsulation, reusable code, Python naming conventions |
| Functionality | 30 | FR1-FR5, BR1-BR4 and R1-R3 work; demo scenarios run |
| Exceptions and validation | 10 | Custom exceptions thrown and handled, input validated, menu never crashes |
| Unit testing | 15 | At least 15 tests covering rules, core logic, reports and exceptions |
| README and demo | 10 | Clear setup steps and a confident demo |
| **Total** | **100** | |

| Band | Marks | Meaning |
|---|---|---|
| Distinction | 85 and above | Everything works, clean code, good tests |
| Merit | 70 to 84 | Complete, with minor gaps |
| Pass | 50 to 69 | Core features work; some rules or tests missing |
| Re-submit | Below 50 | Major features missing |

### Deliverables Checklist

- [ ] 1. ER diagram and SQL scripts (Sprint 1)
- [ ] 2. Entity classes (Sprint 1)
- [ ] 3. Settings file, property reader and connection class and the MongoDB helper (Sprint 2)
- [ ] 4. Service interface and implementation with parameterised queries (Sprint 2)
- [ ] 5. User-defined exceptions, thrown and handled (Sprint 2)
- [ ] 6. MongoDB activity log with insert, find and aggregation (Sprint 2-3)
- [ ] 7. Menu-driven console MainModule covering every functionality (Sprint 3)
- [ ] 8. At least 15 unit tests passing (Sprint 3)
- [ ] 9. README with setup and run instructions (Sprint 3)
- [ ] 10. Code follows the layered structure and naming conventions (All sprints)
- [ ] 11. Single-file submission or GitHub link shared with the trainer and Hexavarsity (Sprint 3)

---

## 18. Requirements Traceability

| Requirement | Business rules | Reports | Tests | Demo | Menu options |
|---|---|---|---|---|---|
| FR1 Register principals, purposes, categories | none | R1 | TC07, TC08 | none | 1-4 |
| FR2 Capture and withdraw consent | BR1, BR2 | R1 | TC01, TC02 | A1 | 5, 6 |
| FR3 Check processing permitted | BR1, BR2 | none | TC01, TC02 | A1 | 7 |
| FR4 Access and erasure workflow | BR3, BR4 | R2 | TC03, TC04, TC05 | A2 | 8, 9 |
| FR5 Records past retention | BR4 | R3 | TC06 | none | 10, 13 |

---

## 19. Assumptions, Risks and Open Questions

### 19.1 Assumptions (record the final list in the README)

- A1. One consent record exists per principal-and-purpose pair; renewing consent updates it rather than adding a second row.
- A2. The 30-day deadline counts calendar days from the request date.
- A3. Escalation is checked when the request list is viewed or when the Privacy Officer runs the overdue check, because a console app has no background scheduler.
- A4. Erasure of data is represented by a status and an anonymisation step; legal hold flags on the retention policy decide whether erasure is refused.
- A5. There is no login; the user chooses their role in the menu.

### 19.2 Risks

| Risk | Mitigation |
|---|---|
| Schema changes late in the project | Freeze the ER diagram at the end of Sprint 1 |
| SQL injection | Parameterised queries only; review in Sprint 2 |
| Connection leaks | Close connections and statements after use; code review |
| Credentials committed by mistake | Settings file in `.gitignore`; commit a sample file only |
| Tests that depend on each other | Separate test database or clean-up after each test |
| Demo failure | Rehearse A1 and A2 before the final demo |

### 19.3 Open Questions

- Which attributes does the trainer expect on each entity? (The schema design is the developer's task.)
- Is Escalated a separate status or a flag on top of the four lifecycle statuses?
- Which retention periods apply to which data categories in the sample data?

---

## 20. Glossary

| Term | Meaning |
|---|---|
| DPDP Act | India's Digital Personal Data Protection Act |
| GDPR | EU General Data Protection Regulation |
| Data principal | The individual whose personal data is processed |
| Processing purpose | The specific reason personal data is used |
| Consent record | Record that a principal has given or withdrawn consent for one purpose |
| Rights request | An access or erasure request raised by a principal |
| Retention period | How long data may be kept before review or erasure |
| Junction table | Table that resolves a many-to-many relationship |
| DAO | Data access object layer |
| CRUD | Create, read, update, delete |
| Sprint | Time-boxed period of work ending in a demo |
