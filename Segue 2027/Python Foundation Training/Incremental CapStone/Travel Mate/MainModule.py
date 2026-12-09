"""TravelMate - Travel Booking System.

Console entry point. Run with:  python MainModule.py
"""

from datetime import datetime
from decimal import Decimal, InvalidOperation

from dao.BookingServiceImpl import BookingServiceImpl
from dao.CustomerServiceImpl import CustomerServiceImpl
from dao.FlightServiceImpl import FlightServiceImpl
from dao.HotelServiceImpl import HotelServiceImpl
from dao.PaymentServiceImpl import PaymentServiceImpl
from dao.TourServiceImpl import TourServiceImpl
from entity.Booking import Booking
from entity.Customer import Customer
from entity.Flight import Flight
from entity.Hotel import Hotel
from entity.Tour import Tour
from exception.BookingException import BookingException
from exception.CustomerNotFoundException import CustomerNotFoundException
from exception.DatabaseConnectionException import DatabaseConnectionException
from exception.DuplicateRecordException import DuplicateRecordException
from exception.FlightNotFoundException import FlightNotFoundException
from exception.HotelNotFoundException import HotelNotFoundException
from exception.InsufficientAvailabilityException import InsufficientAvailabilityException
from exception.PaymentException import PaymentException
from exception.TourNotFoundException import TourNotFoundException

HANDLED_EXCEPTIONS = (
    CustomerNotFoundException,
    FlightNotFoundException,
    HotelNotFoundException,
    TourNotFoundException,
    BookingException,
    PaymentException,
    InsufficientAvailabilityException,
    DatabaseConnectionException,
    DuplicateRecordException,
)


# --------------------------------------------------------------------------
# Input helpers
# --------------------------------------------------------------------------

def read_int(prompt, minimum=None):
    while True:
        raw = input(prompt).strip()
        if not raw:
            print("Input cannot be empty.")
            continue
        try:
            value = int(raw)
        except ValueError:
            print("Please enter a whole number.")
            continue
        if minimum is not None and value < minimum:
            print(f"Value must be at least {minimum}.")
            continue
        return value


def read_decimal(prompt, minimum=None):
    while True:
        raw = input(prompt).strip()
        try:
            value = Decimal(raw).quantize(Decimal("0.01"))
        except (InvalidOperation, ValueError, TypeError):
            print("Please enter a valid amount, e.g. 1500.00")
            continue
        if minimum is not None and value < minimum:
            print(f"Amount must be at least {minimum}.")
            continue
        return value


def read_text(prompt, allow_blank=False, default=None):
    while True:
        raw = input(prompt).strip()
        if not raw:
            if allow_blank:
                return default if default is not None else ""
            print("Input cannot be empty.")
            continue
        return raw


def read_datetime(prompt):
    while True:
        raw = input(prompt).strip()
        for pattern in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                return datetime.strptime(raw, pattern)
            except ValueError:
                continue
        print("Enter date/time as YYYY-MM-DD HH:MM (or YYYY-MM-DD).")


def read_optional_date(prompt):
    raw = input(prompt).strip()
    while True:
        if not raw:
            return None
        try:
            return datetime.strptime(raw, "%Y-%m-%d").date()
        except ValueError:
            raw = input("Invalid date. Enter YYYY-MM-DD, or press Enter to skip: ").strip()


def confirm(prompt):
    return input(prompt).strip().lower() in ("y", "yes")


# --------------------------------------------------------------------------
# Application
# --------------------------------------------------------------------------

class TravelMateApp:
    def __init__(self):
        self.customer_service = CustomerServiceImpl()
        self.flight_service = FlightServiceImpl()
        self.hotel_service = HotelServiceImpl()
        self.tour_service = TourServiceImpl()
        self.booking_service = BookingServiceImpl()
        self.payment_service = PaymentServiceImpl()

    # ------------------------------------------------------------------ run
    def run(self):
        while True:
            print("\n===== TravelMate - Travel Booking System =====")
            print("1. Customer Management")
            print("2. Flight Management")
            print("3. Hotel Management")
            print("4. Tour Management")
            print("5. Booking Management")
            print("6. Payment Management")
            print("7. Reports")
            print("0. Exit")

            choice = input("Choose an option: ").strip()
            try:
                if choice == "1":
                    self.customer_menu()
                elif choice == "2":
                    self.flight_menu()
                elif choice == "3":
                    self.hotel_menu()
                elif choice == "4":
                    self.tour_menu()
                elif choice == "5":
                    self.booking_menu()
                elif choice == "6":
                    self.payment_menu()
                elif choice == "7":
                    self.reports_menu()
                elif choice == "0":
                    print("\nThank you for using TravelMate. Goodbye!")
                    return
                else:
                    print("Invalid option. Please choose 0-7.")
            except HANDLED_EXCEPTIONS as error:
                print(f"\n[!] {error}")
            except (ValueError, InvalidOperation) as error:
                print(f"\n[!] Invalid input: {error}")
            except KeyboardInterrupt:
                print("\nGoodbye!")
                return

    # ------------------------------------------------------------ customers
    def customer_menu(self):
        while True:
            print("\n--- Customer Management ---")
            print("1. Register customer")
            print("2. View customer by ID")
            print("3. Update customer")
            print("4. Delete customer")
            print("5. List all customers")
            print("0. Back")

            choice = input("Choose an option: ").strip()
            try:
                if choice == "1":
                    customer = Customer(
                        first_name=read_text("First name: "),
                        last_name=read_text("Last name: "),
                        email=read_text("Email: "),
                        passport_number=read_text("Passport number: "),
                    )
                    customer_id = self.customer_service.register_customer(customer)
                    print(f"Customer registered successfully with ID {customer_id}.")
                elif choice == "2":
                    customer = self.customer_service.get_customer_by_id(
                        read_int("Customer ID: ", 1)
                    )
                    print(customer)
                elif choice == "3":
                    customer_id = read_int("Customer ID: ", 1)
                    customer = self.customer_service.get_customer_by_id(customer_id)
                    customer.first_name = read_text(
                        f"First name [{customer.first_name}]: ",
                        allow_blank=True,
                        default=customer.first_name,
                    )
                    customer.last_name = read_text(
                        f"Last name [{customer.last_name}]: ",
                        allow_blank=True,
                        default=customer.last_name,
                    )
                    customer.email = read_text(
                        f"Email [{customer.email}]: ",
                        allow_blank=True,
                        default=customer.email,
                    )
                    customer.passport_number = read_text(
                        f"Passport number [{customer.passport_number}]: ",
                        allow_blank=True,
                        default=customer.passport_number,
                    )
                    self.customer_service.update_customer(customer)
                    print("Customer updated successfully.")
                elif choice == "4":
                    customer_id = read_int("Customer ID: ", 1)
                    customer = self.customer_service.get_customer_by_id(customer_id)
                    if confirm(f"Delete customer '{customer.first_name} {customer.last_name}'? (y/n): "):
                        self.customer_service.delete_customer(customer_id)
                        print("Customer deleted successfully.")
                    else:
                        print("Delete cancelled.")
                elif choice == "5":
                    customers = self.customer_service.get_all_customers()
                    if not customers:
                        print("No customers found.")
                    for customer in customers:
                        print(customer)
                elif choice == "0":
                    return
                else:
                    print("Invalid option. Please choose 0-5.")
            except HANDLED_EXCEPTIONS as error:
                print(f"\n[!] {error}")

    # -------------------------------------------------------------- flights
    def flight_menu(self):
        while True:
            print("\n--- Flight Management ---")
            print("1. Add flight")
            print("2. View flight by ID")
            print("3. Search flights")
            print("4. List all flights")
            print("5. Update flight")
            print("6. Delete flight")
            print("0. Back")

            choice = input("Choose an option: ").strip()
            try:
                if choice == "1":
                    flight = Flight(
                        flight_number=read_text("Flight number: ").upper(),
                        origin=read_text("Origin: "),
                        destination=read_text("Destination: "),
                        departure_time=read_datetime("Departure (YYYY-MM-DD HH:MM): "),
                        seats_available=read_int("Seats available: ", 0),
                        price=read_decimal("Price: ", Decimal("0.01")),
                    )
                    flight_id = self.flight_service.add_flight(flight)
                    print(f"Flight added successfully with ID {flight_id}.")
                elif choice == "2":
                    print(self.flight_service.get_flight_by_id(read_int("Flight ID: ", 1)))
                elif choice == "3":
                    origin = read_text("Origin: ")
                    destination = read_text("Destination: ")
                    travel_date = read_optional_date("Date (YYYY-MM-DD, blank = any): ")
                    flights = self.flight_service.search_flights(origin, destination, travel_date)
                    if not flights:
                        print("No matching flights found.")
                    for flight in flights:
                        print(flight)
                elif choice == "4":
                    flights = self.flight_service.get_all_flights()
                    if not flights:
                        print("No flights found.")
                    for flight in flights:
                        print(flight)
                elif choice == "5":
                    flight_id = read_int("Flight ID: ", 1)
                    flight = self.flight_service.get_flight_by_id(flight_id)
                    flight.flight_number = read_text(
                        f"Flight number [{flight.flight_number}]: ",
                        allow_blank=True,
                        default=flight.flight_number,
                    ).upper()
                    flight.origin = read_text(
                        f"Origin [{flight.origin}]: ", allow_blank=True, default=flight.origin
                    )
                    flight.destination = read_text(
                        f"Destination [{flight.destination}]: ",
                        allow_blank=True,
                        default=flight.destination,
                    )
                    print(f"Current departure: {flight.departure_time}")
                    if confirm("Change departure time? (y/n): "):
                        flight.departure_time = read_datetime("Departure (YYYY-MM-DD HH:MM): ")
                    flight.seats_available = read_int(
                        f"Seats available [{flight.seats_available}]: ", 0
                    )
                    flight.price = read_decimal(
                        f"Price [{flight.price}]: ", Decimal("0.01")
                    )
                    self.flight_service.update_flight(flight)
                    print("Flight updated successfully.")
                elif choice == "6":
                    flight_id = read_int("Flight ID: ", 1)
                    flight = self.flight_service.get_flight_by_id(flight_id)
                    if confirm(f"Delete flight {flight.flight_number}? (y/n): "):
                        self.flight_service.delete_flight(flight_id)
                        print("Flight deleted successfully.")
                    else:
                        print("Delete cancelled.")
                elif choice == "0":
                    return
                else:
                    print("Invalid option. Please choose 0-6.")
            except HANDLED_EXCEPTIONS as error:
                print(f"\n[!] {error}")

    # --------------------------------------------------------------- hotels
    def hotel_menu(self):
        while True:
            print("\n--- Hotel Management ---")
            print("1. Add hotel")
            print("2. View hotel by ID")
            print("3. Search hotels by city")
            print("4. List all hotels")
            print("5. Update hotel")
            print("6. Delete hotel")
            print("0. Back")

            choice = input("Choose an option: ").strip()
            try:
                if choice == "1":
                    hotel = Hotel(
                        hotel_name=read_text("Hotel name: "),
                        city=read_text("City: "),
                        rooms_available=read_int("Rooms available: ", 0),
                        price_per_night=read_decimal("Price per night: ", Decimal("0.01")),
                    )
                    hotel_id = self.hotel_service.add_hotel(hotel)
                    print(f"Hotel added successfully with ID {hotel_id}.")
                elif choice == "2":
                    print(self.hotel_service.get_hotel_by_id(read_int("Hotel ID: ", 1)))
                elif choice == "3":
                    hotels = self.hotel_service.search_hotels_by_city(read_text("City: "))
                    if not hotels:
                        print("No hotels found in that city.")
                    for hotel in hotels:
                        print(hotel)
                elif choice == "4":
                    hotels = self.hotel_service.get_all_hotels()
                    if not hotels:
                        print("No hotels found.")
                    for hotel in hotels:
                        print(hotel)
                elif choice == "5":
                    hotel_id = read_int("Hotel ID: ", 1)
                    hotel = self.hotel_service.get_hotel_by_id(hotel_id)
                    hotel.hotel_name = read_text(
                        f"Hotel name [{hotel.hotel_name}]: ",
                        allow_blank=True,
                        default=hotel.hotel_name,
                    )
                    hotel.city = read_text(
                        f"City [{hotel.city}]: ", allow_blank=True, default=hotel.city
                    )
                    hotel.rooms_available = read_int(
                        f"Rooms available [{hotel.rooms_available}]: ", 0
                    )
                    hotel.price_per_night = read_decimal(
                        f"Price per night [{hotel.price_per_night}]: ", Decimal("0.01")
                    )
                    self.hotel_service.update_hotel(hotel)
                    print("Hotel updated successfully.")
                elif choice == "6":
                    hotel_id = read_int("Hotel ID: ", 1)
                    hotel = self.hotel_service.get_hotel_by_id(hotel_id)
                    if confirm(f"Delete hotel {hotel.hotel_name}? (y/n): "):
                        self.hotel_service.delete_hotel(hotel_id)
                        print("Hotel deleted successfully.")
                    else:
                        print("Delete cancelled.")
                elif choice == "0":
                    return
                else:
                    print("Invalid option. Please choose 0-6.")
            except HANDLED_EXCEPTIONS as error:
                print(f"\n[!] {error}")

    # ---------------------------------------------------------------- tours
    def tour_menu(self):
        while True:
            print("\n--- Tour Management ---")
            print("1. Add tour")
            print("2. View tour by ID")
            print("3. Search tours by city")
            print("4. List all tours")
            print("5. Update tour")
            print("6. Delete tour")
            print("0. Back")

            choice = input("Choose an option: ").strip()
            try:
                if choice == "1":
                    tour = Tour(
                        tour_name=read_text("Tour name: "),
                        city=read_text("City: "),
                        slots_available=read_int("Slots available: ", 0),
                        price=read_decimal("Price per slot: ", Decimal("0.01")),
                    )
                    tour_id = self.tour_service.add_tour(tour)
                    print(f"Tour added successfully with ID {tour_id}.")
                elif choice == "2":
                    print(self.tour_service.get_tour_by_id(read_int("Tour ID: ", 1)))
                elif choice == "3":
                    tours = self.tour_service.search_tours_by_city(read_text("City: "))
                    if not tours:
                        print("No tours found in that city.")
                    for tour in tours:
                        print(tour)
                elif choice == "4":
                    tours = self.tour_service.get_all_tours()
                    if not tours:
                        print("No tours found.")
                    for tour in tours:
                        print(tour)
                elif choice == "5":
                    tour_id = read_int("Tour ID: ", 1)
                    tour = self.tour_service.get_tour_by_id(tour_id)
                    tour.tour_name = read_text(
                        f"Tour name [{tour.tour_name}]: ",
                        allow_blank=True,
                        default=tour.tour_name,
                    )
                    tour.city = read_text(
                        f"City [{tour.city}]: ", allow_blank=True, default=tour.city
                    )
                    tour.slots_available = read_int(
                        f"Slots available [{tour.slots_available}]: ", 0
                    )
                    tour.price = read_decimal(
                        f"Price per slot [{tour.price}]: ", Decimal("0.01")
                    )
                    self.tour_service.update_tour(tour)
                    print("Tour updated successfully.")
                elif choice == "6":
                    tour_id = read_int("Tour ID: ", 1)
                    tour = self.tour_service.get_tour_by_id(tour_id)
                    if confirm(f"Delete tour {tour.tour_name}? (y/n): "):
                        self.tour_service.delete_tour(tour_id)
                        print("Tour deleted successfully.")
                    else:
                        print("Delete cancelled.")
                elif choice == "0":
                    return
                else:
                    print("Invalid option. Please choose 0-6.")
            except HANDLED_EXCEPTIONS as error:
                print(f"\n[!] {error}")

    # ------------------------------------------------------------- bookings
    def booking_menu(self):
        while True:
            print("\n--- Booking Management ---")
            print("1. New booking")
            print("2. View booking by ID")
            print("3. Booking history for a customer")
            print("4. Cancel booking")
            print("5. List all bookings")
            print("0. Back")

            choice = input("Choose an option: ").strip()
            try:
                if choice == "1":
                    customer_id = read_int("Customer ID: ", 1)
                    booking_type = read_text("Booking type (Flight/Hotel/Tour): ").capitalize()
                    reference_id = read_int(f"{booking_type} ID: ", 1)
                    quantity = read_int("Quantity (seats/rooms/slots): ", 1)
                    nights = 1
                    if booking_type == "Hotel":
                        nights = read_int("Number of nights: ", 1)
                    booking = self.booking_service.create_booking(
                        customer_id, booking_type, reference_id, quantity, nights
                    )
                    print("Booking created successfully:")
                    print(booking)
                elif choice == "2":
                    print(self.booking_service.get_booking_by_id(read_int("Booking ID: ", 1)))
                elif choice == "3":
                    bookings = self.booking_service.get_bookings_by_customer(
                        read_int("Customer ID: ", 1)
                    )
                    if not bookings:
                        print("No bookings found for this customer.")
                    for booking in bookings:
                        print(booking)
                elif choice == "4":
                    booking_id = read_int("Booking ID: ", 1)
                    booking = self.booking_service.get_booking_by_id(booking_id)
                    print(booking)
                    if confirm("Cancel this booking? (y/n): "):
                        self.booking_service.cancel_booking(booking_id)
                        print("Booking cancelled and availability restored.")
                    else:
                        print("Cancellation aborted.")
                elif choice == "5":
                    bookings = self.booking_service.get_all_bookings()
                    if not bookings:
                        print("No bookings found.")
                    for booking in bookings:
                        print(booking)
                elif choice == "0":
                    return
                else:
                    print("Invalid option. Please choose 0-5.")
            except HANDLED_EXCEPTIONS as error:
                print(f"\n[!] {error}")

    # ------------------------------------------------------------- payments
    def payment_menu(self):
        while True:
            print("\n--- Payment Management ---")
            print("1. Make payment")
            print("2. Payment history for a booking")
            print("3. Balance due")
            print("0. Back")

            choice = input("Choose an option: ").strip()
            try:
                if choice == "1":
                    booking_id = read_int("Booking ID: ", 1)
                    amount = read_decimal("Amount: ", Decimal("0.01"))
                    method = read_text("Method (Card/UPI/NetBanking/Cash): ")
                    payment = self.payment_service.make_payment(booking_id, amount, method)
                    print("Payment recorded successfully:")
                    print(payment)
                    balance = self.payment_service.get_balance_due(booking_id)
                    if balance > 0:
                        print(f"Remaining balance: {balance}")
                    else:
                        print("Booking is fully paid and confirmed.")
                elif choice == "2":
                    payments = self.payment_service.get_payments_by_booking(
                        read_int("Booking ID: ", 1)
                    )
                    if not payments:
                        print("No payments found for this booking.")
                    for payment in payments:
                        print(payment)
                elif choice == "3":
                    booking_id = read_int("Booking ID: ", 1)
                    print(f"Balance due: {self.payment_service.get_balance_due(booking_id)}")
                elif choice == "0":
                    return
                else:
                    print("Invalid option. Please choose 0-3.")
            except HANDLED_EXCEPTIONS as error:
                print(f"\n[!] {error}")

    # -------------------------------------------------------------- reports
    def reports_menu(self):
        while True:
            print("\n--- Reports ---")
            print("1. Total revenue")
            print("2. Bookings by type")
            print("3. Most booked destination")
            print("4. Bookings per customer")
            print("0. Back")

            choice = input("Choose an option: ").strip()
            try:
                if choice == "1":
                    revenue = self.payment_service.get_total_revenue()
                    print(f"Total revenue collected: {revenue}")
                elif choice == "2":
                    rows = self.booking_service.get_bookings_by_type()
                    if not rows:
                        print("No bookings found.")
                    else:
                        print(f"{'Type':<12}{'Bookings':>10}")
                        for booking_type, count in rows:
                            print(f"{booking_type:<12}{count:>10}")
                elif choice == "3":
                    result = self.booking_service.get_most_booked_destination()
                    if result is None:
                        print("No bookings found.")
                    else:
                        destination, count = result
                        print(f"Most booked destination: {destination} ({count} booking(s))")
                elif choice == "4":
                    rows = self.booking_service.get_bookings_per_customer()
                    if not rows:
                        print("No customers found.")
                    else:
                        print(f"{'ID':<6}{'Customer':<25}{'Bookings':>10}")
                        for customer_id, first_name, last_name, count in rows:
                            name = f"{first_name} {last_name}"
                            print(f"{customer_id:<6}{name:<25}{count:>10}")
                elif choice == "0":
                    return
                else:
                    print("Invalid option. Please choose 0-4.")
            except HANDLED_EXCEPTIONS as error:
                print(f"\n[!] {error}")


def main():
    print("Welcome to TravelMate - Travel Booking System")
    app = TravelMateApp()
    try:
        app.run()
    except KeyboardInterrupt:
        print("\nGoodbye!")


if __name__ == "__main__":
    main()
