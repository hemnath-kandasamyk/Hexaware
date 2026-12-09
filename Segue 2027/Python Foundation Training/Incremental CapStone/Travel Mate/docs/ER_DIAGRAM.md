# TravelMate — ER Diagram

![TravelMate SQL Server ER diagram](ER_DIAGRAM.png)

- **Image:** [`ER_DIAGRAM.png`](ER_DIAGRAM.png)
- **Source of truth:** [`TravelMate.sql`](TravelMate.sql)

---

## 1. Mermaid diagram

GitHub, GitLab and VS Code render this automatically.

```mermaid
erDiagram
    CUSTOMER ||--o{ BOOKING : "places"
    BOOKING  ||--o{ PAYMENT : "has"
    BOOKING  }o..|| FLIGHT : "ReferenceID (Flight)"
    BOOKING  }o..|| HOTEL  : "ReferenceID (Hotel)"
    BOOKING  }o..|| TOUR   : "ReferenceID (Tour)"

    CUSTOMER {
        int      CustomerID      PK
        varchar  FirstName
        varchar  LastName
        varchar  Email           UK
        varchar  PassportNumber  UK
    }

    FLIGHT {
        int      FlightID        PK
        varchar  FlightNumber    UK
        varchar  Origin
        varchar  Destination
        datetime DepartureTime
        int      SeatsAvailable
        decimal  Price
    }

    HOTEL {
        int      HotelID         PK
        varchar  HotelName
        varchar  City
        int      RoomsAvailable
        decimal  PricePerNight
    }

    TOUR {
        int      TourID          PK
        varchar  TourName
        varchar  City
        int      SlotsAvailable
        decimal  Price
    }

    BOOKING {
        int      BookingID       PK
        int      CustomerID      FK
        datetime BookingDate
        varchar  BookingType
        int      ReferenceID
        int      Quantity
        int      Nights
        varchar  Status
        decimal  TotalAmount
    }

    PAYMENT {
        int      PaymentID       PK
        int      BookingID       FK
        decimal  AmountPaid
        datetime PaymentDate
        varchar  Method
    }
```

> Mermaid omits column lengths. The exact SQL Server types and constraints are
> listed in section 3 below.

---

## 2. Relationships

| Relationship | Cardinality | Enforced by | Meaning |
|---|---|---|---|
| `Customer → Booking` | 1 : N | `Booking.CustomerID` FK → `Customer.CustomerID` | One customer can place many bookings |
| `Booking → Payment` | 1 : N | `Payment.BookingID` FK → `Booking.BookingID` | One booking can be paid in several instalments |
| `Booking → Flight` | N : 1 | **Logical only** (`BookingType = 'Flight'` + `ReferenceID`) | One flight can appear in many bookings |
| `Booking → Hotel` | N : 1 | **Logical only** (`BookingType = 'Hotel'` + `ReferenceID`) | One hotel can appear in many bookings |
| `Booking → Tour` | N : 1 | **Logical only** (`BookingType = 'Tour'` + `ReferenceID`) | One tour can appear in many bookings |

**Polymorphic reference.** `Booking.ReferenceID` points into one of three tables;
which one is decided by `Booking.BookingType`. A real foreign key is impossible, so the
DAO validates the reference before inserting the booking.

---

## 3. Exact columns and constraints

### Customer

| Column | Type | Key / constraint |
|---|---|---|
| CustomerID | `INT IDENTITY(1,1)` | PK |
| FirstName | `VARCHAR(50)` | NOT NULL |
| LastName | `VARCHAR(50)` | NOT NULL |
| Email | `VARCHAR(100)` | NOT NULL, UNIQUE |
| PassportNumber | `VARCHAR(20)` | NOT NULL, UNIQUE |

### Flight

| Column | Type | Key / constraint |
|---|---|---|
| FlightID | `INT IDENTITY(1,1)` | PK |
| FlightNumber | `VARCHAR(10)` | NOT NULL, UNIQUE |
| Origin | `VARCHAR(50)` | NOT NULL |
| Destination | `VARCHAR(50)` | NOT NULL |
| DepartureTime | `DATETIME` | NOT NULL |
| SeatsAvailable | `INT` | NOT NULL, CHECK `>= 0` |
| Price | `DECIMAL(10,2)` | NOT NULL, CHECK `> 0` |

### Hotel

| Column | Type | Key / constraint |
|---|---|---|
| HotelID | `INT IDENTITY(1,1)` | PK |
| HotelName | `VARCHAR(100)` | NOT NULL |
| City | `VARCHAR(50)` | NOT NULL |
| RoomsAvailable | `INT` | NOT NULL, CHECK `>= 0` |
| PricePerNight | `DECIMAL(10,2)` | NOT NULL, CHECK `> 0` |

### Tour

| Column | Type | Key / constraint |
|---|---|---|
| TourID | `INT IDENTITY(1,1)` | PK |
| TourName | `VARCHAR(100)` | NOT NULL |
| City | `VARCHAR(50)` | NOT NULL |
| SlotsAvailable | `INT` | NOT NULL, CHECK `>= 0` |
| Price | `DECIMAL(10,2)` | NOT NULL, CHECK `> 0` |

### Booking

| Column | Type | Key / constraint |
|---|---|---|
| BookingID | `INT IDENTITY(1,1)` | PK |
| CustomerID | `INT` | NOT NULL, FK → `Customer(CustomerID)` |
| BookingDate | `DATETIME` | NOT NULL, DEFAULT `GETDATE()` |
| BookingType | `VARCHAR(10)` | NOT NULL, CHECK in (`Flight`, `Hotel`, `Tour`) |
| ReferenceID | `INT` | NOT NULL, polymorphic reference (no FK) |
| Quantity | `INT` | NOT NULL, DEFAULT 1, CHECK `>= 1` |
| Nights | `INT` | NOT NULL, DEFAULT 1, CHECK `>= 1` |
| Status | `VARCHAR(15)` | NOT NULL, DEFAULT `Pending`, CHECK in (`Pending`, `Confirmed`, `Cancelled`) |
| TotalAmount | `DECIMAL(10,2)` | NOT NULL, CHECK `>= 0` |

### Payment

| Column | Type | Key / constraint |
|---|---|---|
| PaymentID | `INT IDENTITY(1,1)` | PK |
| BookingID | `INT` | NOT NULL, FK → `Booking(BookingID)` |
| AmountPaid | `DECIMAL(10,2)` | NOT NULL, CHECK `> 0` |
| PaymentDate | `DATETIME` | NOT NULL, DEFAULT `GETDATE()` |
| Method | `VARCHAR(20)` | NOT NULL, CHECK in (`Card`, `UPI`, `NetBanking`, `Cash`) |

---

## 4. Notes

- Primary keys are `IDENTITY` columns, so they are generated by SQL Server.
- Unique constraints on `Email`, `PassportNumber` and `FlightNumber` also create
  unique indexes.
- `Booking.Quantity` and `Booking.Nights` are additive columns required so that
  cancellation restores the right number of seats/rooms/slots and hotel stays are
  priced per night. Both default to 1.
- Money is stored as `DECIMAL(10,2)` and handled as Python `Decimal`, never `float`.
- Deleting a customer is blocked while active (non-cancelled) bookings exist.
  If only cancelled bookings remain, their payments and booking rows are removed
  in the same transaction before the customer row is deleted.
