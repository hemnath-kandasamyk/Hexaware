/* ============================================================
   TravelMate - Travel Booking System
   SQL Server schema + sample data

   Run with:
     sqlcmd -S localhost\SQLEXPRESS -E -C -i TravelMate.sql
   or open this file in SQL Server Management Studio and execute it.

   NOTE: Booking.Quantity and Booking.Nights are stored so that
   pricing and availability restoration on cancellation are exact
   (the DAO needs to know how many seats / rooms / slots to give
   back). They are additive columns on top of the base design.
   ============================================================ */

IF DB_ID('TravelMate') IS NULL
    CREATE DATABASE TravelMate;
GO

USE TravelMate;
GO

/* Drop in dependency order so the script can be re-run safely. */
IF OBJECT_ID('dbo.Payment', 'U') IS NOT NULL DROP TABLE dbo.Payment;
IF OBJECT_ID('dbo.Booking', 'U') IS NOT NULL DROP TABLE dbo.Booking;
IF OBJECT_ID('dbo.Tour', 'U') IS NOT NULL DROP TABLE dbo.Tour;
IF OBJECT_ID('dbo.Hotel', 'U') IS NOT NULL DROP TABLE dbo.Hotel;
IF OBJECT_ID('dbo.Flight', 'U') IS NOT NULL DROP TABLE dbo.Flight;
IF OBJECT_ID('dbo.Customer', 'U') IS NOT NULL DROP TABLE dbo.Customer;
GO

CREATE TABLE Customer (
    CustomerID      INT IDENTITY(1,1) PRIMARY KEY,
    FirstName       VARCHAR(50)  NOT NULL,
    LastName        VARCHAR(50)  NOT NULL,
    Email           VARCHAR(100) NOT NULL UNIQUE,
    PassportNumber  VARCHAR(20)  NOT NULL UNIQUE
);

CREATE TABLE Flight (
    FlightID        INT IDENTITY(1,1) PRIMARY KEY,
    FlightNumber    VARCHAR(10)  NOT NULL UNIQUE,
    Origin          VARCHAR(50)  NOT NULL,
    Destination     VARCHAR(50)  NOT NULL,
    DepartureTime   DATETIME     NOT NULL,
    SeatsAvailable  INT          NOT NULL CHECK (SeatsAvailable >= 0),
    Price           DECIMAL(10,2) NOT NULL CHECK (Price > 0)
);

CREATE TABLE Hotel (
    HotelID         INT IDENTITY(1,1) PRIMARY KEY,
    HotelName       VARCHAR(100) NOT NULL,
    City            VARCHAR(50)  NOT NULL,
    RoomsAvailable  INT          NOT NULL CHECK (RoomsAvailable >= 0),
    PricePerNight   DECIMAL(10,2) NOT NULL CHECK (PricePerNight > 0)
);

CREATE TABLE Tour (
    TourID          INT IDENTITY(1,1) PRIMARY KEY,
    TourName        VARCHAR(100) NOT NULL,
    City            VARCHAR(50)  NOT NULL,
    SlotsAvailable  INT          NOT NULL CHECK (SlotsAvailable >= 0),
    Price           DECIMAL(10,2) NOT NULL CHECK (Price > 0)
);

CREATE TABLE Booking (
    BookingID    INT IDENTITY(1,1) PRIMARY KEY,
    CustomerID   INT NOT NULL,
    BookingDate  DATETIME NOT NULL DEFAULT GETDATE(),
    BookingType  VARCHAR(10) NOT NULL CHECK (BookingType IN ('Flight','Hotel','Tour')),
    ReferenceID  INT NOT NULL,
    Quantity     INT NOT NULL DEFAULT 1 CHECK (Quantity >= 1),
    Nights       INT NOT NULL DEFAULT 1 CHECK (Nights >= 1),
    Status       VARCHAR(15) NOT NULL DEFAULT 'Pending'
                 CHECK (Status IN ('Pending','Confirmed','Cancelled')),
    TotalAmount  DECIMAL(10,2) NOT NULL CHECK (TotalAmount >= 0),
    FOREIGN KEY (CustomerID) REFERENCES Customer(CustomerID)
);

CREATE TABLE Payment (
    PaymentID    INT IDENTITY(1,1) PRIMARY KEY,
    BookingID    INT NOT NULL,
    AmountPaid   DECIMAL(10,2) NOT NULL CHECK (AmountPaid > 0),
    PaymentDate  DATETIME NOT NULL DEFAULT GETDATE(),
    Method       VARCHAR(20) NOT NULL CHECK (Method IN ('Card','UPI','NetBanking','Cash')),
    FOREIGN KEY (BookingID) REFERENCES Booking(BookingID)
);
GO

/* ------------------------- Sample data ------------------------- */

INSERT INTO Customer (FirstName, LastName, Email, PassportNumber) VALUES
('Aarav',  'Kumar', 'aarav.kumar@example.com',  'P1234567'),
('Diya',   'Sharma', 'diya.sharma@example.com',  'P2345678'),
('Rohan',  'Mehta', 'rohan.mehta@example.com',  'P3456789'),
('Ananya', 'Iyer', 'ananya.iyer@example.com',   'P4567890'),
('Kabir',  'Nair', 'kabir.nair@example.com',    'P5678901');

INSERT INTO Flight (FlightNumber, Origin, Destination, DepartureTime, SeatsAvailable, Price) VALUES
('AI101', 'Chennai',   'Delhi',     '2026-12-20 08:00:00', 60, 7500.00),
('AI202', 'Mumbai',    'Bengaluru', '2026-12-22 10:30:00', 45, 5200.00),
('6E303', 'Delhi',     'Goa',       '2026-12-24 14:15:00', 30, 4800.00),
('SG404', 'Bengaluru', 'Kochi',     '2026-12-26 06:45:00', 25, 3500.00),
('UK505', 'Hyderabad', 'Mumbai',    '2026-12-28 18:00:00', 40, 6100.00),
('AI606', 'Chennai',   'Singapore', '2027-01-05 23:30:00', 20, 18500.00);

INSERT INTO Hotel (HotelName, City, RoomsAvailable, PricePerNight) VALUES
('Taj Coromandel',      'Chennai',   15, 6500.00),
('Marriott Whitefield', 'Bengaluru', 20, 7800.00),
('Radisson Blu',        'Delhi',     12, 5900.00),
('Cidade de Goa',       'Goa',       18, 8200.00),
('Fragrant Nature',     'Kochi',     10, 5400.00);

INSERT INTO Tour (TourName, City, SlotsAvailable, Price) VALUES
('Munnar Tea Garden Tour', 'Munnar',    12, 2500.00),
('Goa Beaches & Forts',    'Goa',       20, 3200.00),
('Old Delhi Heritage Walk','Delhi',     15, 1800.00),
('Backwaters Day Cruise',  'Alleppey',   8, 4200.00),
('Nandi Hills Sunrise Trek','Bengaluru', 10, 1500.00);

/* 4 bookings: 2 Flight, 1 Hotel, 1 Tour */
INSERT INTO Booking (CustomerID, BookingDate, BookingType, ReferenceID, Quantity, Nights, Status, TotalAmount) VALUES
((SELECT CustomerID FROM Customer WHERE Email = 'aarav.kumar@example.com'),
 '2026-12-08 09:15:00', 'Flight', (SELECT FlightID FROM Flight WHERE FlightNumber = 'AI101'), 2, 1, 'Pending',   15000.00),
((SELECT CustomerID FROM Customer WHERE Email = 'diya.sharma@example.com'),
 '2026-12-08 10:05:00', 'Hotel',  (SELECT HotelID FROM Hotel WHERE HotelName = 'Taj Coromandel'), 1, 3, 'Confirmed', 19500.00),
((SELECT CustomerID FROM Customer WHERE Email = 'rohan.mehta@example.com'),
 '2026-12-08 11:30:00', 'Tour',   (SELECT TourID FROM Tour WHERE TourName = 'Goa Beaches & Forts'), 2, 1, 'Pending', 6400.00),
((SELECT CustomerID FROM Customer WHERE Email = 'aarav.kumar@example.com'),
 '2026-12-08 12:10:00', 'Tour',   (SELECT TourID FROM Tour WHERE TourName = 'Munnar Tea Garden Tour'), 1, 1, 'Confirmed', 2500.00);

/* 3 payments (booking 2 and booking 4 are fully paid -> Confirmed) */
INSERT INTO Payment (BookingID, AmountPaid, PaymentDate, Method) VALUES
(1, 5000.00,  '2026-12-08 09:20:00', 'Card'),
(2, 19500.00, '2026-12-08 10:10:00', 'UPI'),
(4, 2500.00,  '2026-12-08 12:15:00', 'Cash');
GO

PRINT 'TravelMate database created successfully.';
GO
