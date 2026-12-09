# TravelMate - Travel Booking System

A console-based travel booking application for **Wayfarer Journeys Ltd.**, built with
**Python 3.10+**, **SQL Server** and **pyodbc**. It manages customers, flights, hotels and
tours, creates bookings, tracks partial payments, restores availability on cancellation
and produces simple reports.

```
Entity  ->  DAO (interface + SQL implementation)  ->  Main module (console menus)
```

---

## 1. Features

| Area | What works |
|---|---|
| Customers | Register, view, update, delete, list; duplicate email/passport prevented |
| Flights | Add, view, search by route + date, update, delete; seat adjustment |
| Hotels | Add, view, search by city, update, delete; room adjustment |
| Tours | Add, view, search by city, update, delete; slot adjustment |
| Bookings | Create (Flight/Hotel/Tour), view, history by customer, cancel, list |
| Payments | Partial payments, balance due, payment history, automatic confirmation |
| Reports | Total revenue, bookings by type, most booked destination, bookings per customer |
| Safety | Custom exceptions, friendly console messages, no raw stack traces |

**Business rules implemented**

- A customer must exist and the referenced flight/hotel/tour must exist.
- `BookingType` is one of `Flight`, `Hotel`, `Tour`; `ReferenceID` is validated against the matching table.
- Booking is rejected when availability is lower than the requested quantity.
- Totals: `Flight = Price x seats`, `Hotel = PricePerNight x nights x rooms`, `Tour = Price x slots`.
- New bookings are `Pending` and become `Confirmed` when total payments reach `TotalAmount`.
- Payments are rejected for cancelled bookings, invalid methods, non-positive amounts and overpayment.
- Cancelling restores seats/rooms/slots and sets the booking to `Cancelled`; it cannot be cancelled again.
- Flights whose `DepartureTime` is in the past cannot be booked.
- Email and passport number are unique per customer.

---

## 2. Project structure

```
TravelMate/
|-- TravelMate.sql              # schema + sample data
|-- MainModule.py               # console entry point
|-- requirements.txt
|-- README.md
|-- plan.md
|-- dao/                        # 6 interfaces + 6 SQL implementations
|-- entity/                     # 6 entity classes
|-- exception/                  # custom exceptions
|-- test/                       # unittest suite
`-- util/
    |-- DBConnUtil.py
    |-- PropertyUtil.py
    |-- db.properties           # local credentials (git-ignored)
    `-- db.properties.example
```

### 2.1 ER diagram

![TravelMate SQL Server ER diagram](ER_DIAGRAM.png)

The image is generated from `TravelMate.sql`. See [`ER_DIAGRAM.md`](ER_DIAGRAM.md)
for column-level constraints and a Mermaid version that renders on GitHub.

---

## 3. Setup

### 3.1 Prerequisites

- Python 3.10 or newer
- SQL Server Express (or any SQL Server instance)
- **ODBC Driver 17 for SQL Server** (18 also works)
- `pyodbc`

### 3.2 Install

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 3.3 Create the database

```powershell
sqlcmd -S localhost\SQLEXPRESS -E -C -i TravelMate.sql
```

Or open `TravelMate.sql` in SQL Server Management Studio and execute it. The script creates
the `TravelMate` database, the six tables and the sample data (5 customers, 6 flights,
5 hotels, 5 tours, 4 bookings, 3 payments).

### 3.4 Configure the connection

Edit `util/db.properties`:

```ini
[db]
driver=ODBC Driver 17 for SQL Server
server=localhost\SQLEXPRESS
database=TravelMate
trusted_connection=yes
trust_server_certificate=yes
```

For SQL Server authentication use:

```ini
trusted_connection=no
user=sa
password=YourPasswordHere
```

`db.properties` is listed in `.gitignore`; `db.properties.example` is the committed template.

### 3.5 Run

```powershell
python MainModule.py
```

### 3.6 Run the tests

```powershell
python -m unittest discover -s test -v
```

The suite creates its own uniquely named records and removes them afterwards, so it is safe
to run repeatedly. It needs a live database.

---

## 4. Test coverage (26 tests)

| File | Cases |
|---|---|
| `test/TestCustomer.py` | register, duplicate email, unknown ID, update, delete |
| `test/TestFlight.py` | add/get, search by route + date, unknown ID, seat updates, negative guard, delete |
| `test/TestBooking.py` | availability reduction, hotel night pricing, tour pricing, cancel/restore, double cancel, overbooking, past flight, invalid type, delete customer with cancelled booking |
| `test/TestPayment.py` | partial payment stays Pending, full payment confirms, overpayment, cancelled booking, invalid method, revenue |

---

## 5. Design notes

- **Transactions:** `create_booking`, `cancel_booking` and `make_payment` set
  `conn.autocommit = False` and commit/rollback explicitly. Booking rows lock the
  inventory row with `WITH (UPDLOCK, ROWLOCK)` before decrementing availability, so two
  concurrent bookings cannot oversell.
- **Two additive columns:** `Booking.Quantity` and `Booking.Nights` are stored because the
  cancellation path must know exactly how many seats/rooms/slots to restore and because
  hotel pricing depends on nights. They default to 1.
- **Extra exception:** `DuplicateRecordException` reports duplicate email, passport number
  or flight number instead of leaking a raw `pyodbc.IntegrityError`.
- **Polymorphic bookings:** `Booking.ReferenceID` cannot be a real foreign key because it
  targets one of three tables; the DAO validates it per `BookingType`.
- **Refunds** are intentionally out of scope for v1 (listed as a future enhancement).

---

## 6. Future enhancements

- Refund calculation on cancellation and a refund ledger
- Login/roles (Admin vs Customer)
- Round-trip and multi-passenger flight bookings
- Hotel date-range availability instead of a single room counter
- Flask/Django REST API over the same DAO layer
- Invoice PDF and email confirmation
