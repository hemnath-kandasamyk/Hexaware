# Entity-Relationship Diagram

![Rendered ER diagram](er_diagram.png)

The schema is in third normal form (3NF). All seven entities from the problem
statement are represented, with `purpose_data_category` as the junction table.
The rendered image above is generated from the same design; the Mermaid and
ASCII versions below are kept as editable sources.

## Mermaid ER diagram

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
        nvarchar full_name
        nvarchar email UK
        nvarchar phone
        date registered_on
    }
    PROCESSING_PURPOSE {
        int purpose_id PK
        nvarchar purpose_name UK
        nvarchar description
    }
    DATA_CATEGORY {
        int category_id PK
        nvarchar category_name UK
        nvarchar sensitivity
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
        nvarchar status
        datetime2 withdrawn_on
    }
    RIGHTS_REQUEST {
        int request_id PK
        int principal_id FK
        nvarchar request_type
        date request_date
        date due_date
        nvarchar status
        date completed_on
        nvarchar reason
    }
    RETENTION_POLICY {
        int policy_id PK
        int category_id FK, UK
        int retention_days
        bit legal_hold
        nvarchar legal_basis
    }
```

## ASCII overview

```text
+-------------------+        +------------------+        +------------------+
|  DATA_PRINCIPAL   |        |  CONSENT_RECORD  |        | PROCESSING_      |
|-------------------|  1   n |------------------| n   1  | PURPOSE          |
| principal_id (PK) |--------| consent_id (PK)  |--------| purpose_id (PK)  |
| full_name         |        | principal_id FK  |        | purpose_name UK  |
| email (UK)        |        | purpose_id FK    |        | description      |
| phone             |        | consent_date     |        +------------------+
| registered_on     |        | expiry_date      |                 | 1
+-------------------+        | status           |                 |
        | 1                  | withdrawn_on     |                 | n
        |                    +------------------+        +----------------------+
        | n                                              | PURPOSE_DATA_CATEGORY|
        |                                                |----------------------|
+-------------------+                                    | purpose_id PK/FK     |
|  RIGHTS_REQUEST   |                                    | category_id PK/FK    |
|-------------------|                                    +----------------------+
| request_id (PK)   |                                              | n
| principal_id FK   |                                              | 1
| request_type      |                                    +------------------+
| request_date      |                                    |  DATA_CATEGORY   |
| due_date          |                                    |------------------|
| status            |                                    | category_id (PK) |
| completed_on      |                                    | category_name UK |
| reason            |                                    | sensitivity      |
+-------------------+                                    +------------------+
                                                                  | 1
                                                                  | 0..1
                                                         +------------------+
                                                         | RETENTION_POLICY |
                                                         |------------------|
                                                         | policy_id (PK)   |
                                                         | category_id FK UK|
                                                         | retention_days   |
                                                         | legal_hold       |
                                                         | legal_basis      |
                                                         +------------------+
```

A rendered PNG can be produced from the Mermaid block with any Mermaid renderer
and saved as `docs/er_diagram.png`; the Mermaid source above is the canonical
diagram.

## Relationships

| Relationship | Cardinality | Implementation |
|---|---|---|
| Data principal gives consent | 1 : N | `consent_record.principal_id` FK |
| Processing purpose covered by consent | 1 : N | `consent_record.purpose_id` FK |
| Principal and purpose | M : N | Resolved by `consent_record`, UNIQUE `(principal_id, purpose_id)` |
| Purpose uses data category | M : N | Junction `purpose_data_category` |
| Principal raises rights requests | 1 : N | `rights_request.principal_id` FK |
| Category governed by retention policy | 1 : 0..1 | UNIQUE `retention_policy.category_id` |

## Normalisation notes

- Every table has a single-column primary key except the junction table, whose
  key is the pair `(purpose_id, category_id)`.
- No repeating groups: consent, requests and category links are separate rows.
- No transitive dependencies: `data_category` holds only category facts, while
  `retention_policy` holds retention facts keyed by category.
- `consent_record` stores the consent event for one principal and purpose, with
  a UNIQUE constraint enforcing one current record per pair (assumption A1).
- `rights_request.completed_on` and `reason` are stored on the request, not on
  the principal, because they describe that specific request.

## Constraints that enforce the business rules

| Constraint | Purpose |
|---|---|
| `uq_consent_principal_purpose` | One consent record per principal/purpose (A1) |
| `ck_consent_status` | Active / Withdrawn / Expired only |
| `ck_consent_withdrawn` | A withdrawn record must carry its withdrawal timestamp (BR2) |
| `ck_consent_dates` | Expiry cannot precede the consent date |
| `ck_rights_type` | Access or Erasure only |
| `ck_rights_status` | Received / InProgress / Completed / Rejected / Escalated |
| `ck_rights_due` | Due date cannot precede the request date |
| `ck_retention_days` | Retention period must be positive |
| Foreign keys | No consent, request, link or policy for a missing parent |

BR1, BR3 and BR4 additionally depend on the current date and workflow state, so
they are enforced in the service layer and covered by unit tests.
