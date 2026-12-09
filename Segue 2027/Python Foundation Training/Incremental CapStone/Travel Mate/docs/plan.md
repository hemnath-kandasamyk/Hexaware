# TravelMate - Implementation Plan and Status

## Scope

Console-based travel booking system in Python with a SQL Server database, following the
layered `entity -> dao (interface + implementation) -> main` structure.

## Phases

| # | Phase | Output | Status |
|---|---|---|---|
| 1 | Setup | Folders, `__init__.py` files, `requirements.txt`, `.gitignore` | Done |
| 2 | Database | `TravelMate.sql` with schema + sample data, executed on `localhost\SQLEXPRESS` | Done |
| 3 | Util | `PropertyUtil` (db.properties), `DBConnUtil` | Done |
| 4 | Entity | 6 entity classes with private fields, properties, `__str__` | Done |
| 5 | Exception | 8 specified exceptions + `DuplicateRecordException` | Done |
| 6 | DAO - master data | Customer, Flight, Hotel, Tour interfaces + implementations | Done |
| 7 | DAO - business flow | Booking + Payment with transactions, availability, balances | Done |
| 8 | Main module | Menus, input validation, friendly error handling | Done |
| 9 | Tests | 26 unittest cases, all passing against SQL Server | Done |
| 10 | Polish | README, plan, requirements, git-ignore | Done |

## Verification

```
python -m unittest discover -s test -v
Ran 26 tests ... OK
```

Manual checks: sample reports return revenue 27000.00, bookings by type
Flight 1 / Hotel 1 / Tour 2, and bookings per customer as expected.

## Decisions and deviations

1. **`Booking.Quantity` and `Booking.Nights` added** - required to restore the correct
   number of seats/rooms/slots on cancellation and to price hotel stays by night.
   Defaults are 1, so existing inserts keep working.
2. **`DuplicateRecordException` added** - unique email/passport/flight-number violations
   are reported as a domain error rather than a raw database error.
3. **Windows authentication by default** - `util/db.properties` uses
   `trusted_connection=yes` for the local `localhost\SQLEXPRESS` instance; SQL
   authentication keys are documented as an alternative.
4. **Refunds not implemented** - listed as a v1 out-of-scope/future enhancement in the
   requirements.
5. **Reports live in the existing services** - revenue in `PaymentServiceImpl`, the other
   three reports in `BookingServiceImpl`, keeping the required 6 interfaces and 6
   implementations.

## Demo flow

1. Register a customer (or use sample customer 1).
2. Book a flight (`Booking -> New booking`, type `Flight`, quantity 2).
3. Book a hotel (`Hotel`, nights 3).
4. View the customer's booking history.
5. Pay part of a booking, then pay the balance and see it become `Confirmed`.
6. Cancel a booking and confirm availability is restored.
7. Open Reports for revenue, bookings by type, top destination and bookings per customer.
