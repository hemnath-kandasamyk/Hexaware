from decimal import Decimal


class Booking:
    """A booking of one Flight, Hotel or Tour for a customer."""

    def __init__(self, booking_id=0, customer_id=0, booking_date=None, booking_type="",
                 reference_id=0, quantity=1, nights=1, status="Pending",
                 total_amount=Decimal("0.00")):
        self.__booking_id = booking_id
        self.__customer_id = customer_id
        self.__booking_date = booking_date
        self.__booking_type = booking_type
        self.__reference_id = reference_id
        self.__quantity = quantity
        self.__nights = nights
        self.__status = status
        self.__total_amount = total_amount

    @property
    def booking_id(self):
        return self.__booking_id

    @booking_id.setter
    def booking_id(self, value):
        self.__booking_id = value

    @property
    def customer_id(self):
        return self.__customer_id

    @customer_id.setter
    def customer_id(self, value):
        self.__customer_id = value

    @property
    def booking_date(self):
        return self.__booking_date

    @booking_date.setter
    def booking_date(self, value):
        self.__booking_date = value

    @property
    def booking_type(self):
        return self.__booking_type

    @booking_type.setter
    def booking_type(self, value):
        self.__booking_type = value

    @property
    def reference_id(self):
        return self.__reference_id

    @reference_id.setter
    def reference_id(self, value):
        self.__reference_id = value

    @property
    def quantity(self):
        return self.__quantity

    @quantity.setter
    def quantity(self, value):
        self.__quantity = value

    @property
    def nights(self):
        return self.__nights

    @nights.setter
    def nights(self, value):
        self.__nights = value

    @property
    def status(self):
        return self.__status

    @status.setter
    def status(self, value):
        self.__status = value

    @property
    def total_amount(self):
        return self.__total_amount

    @total_amount.setter
    def total_amount(self, value):
        self.__total_amount = value

    def __str__(self):
        return (
            f"[{self.__booking_id}] Customer {self.__customer_id} | {self.__booking_type} "
            f"ref {self.__reference_id} | Qty: {self.__quantity} | Nights: {self.__nights} | "
            f"Booked: {self.__booking_date} | Status: {self.__status} | "
            f"Total: {self.__total_amount}"
        )
