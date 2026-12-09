from decimal import Decimal


class Payment:
    """A payment made against a booking."""

    def __init__(self, payment_id=0, booking_id=0, amount_paid=Decimal("0.00"),
                 payment_date=None, method=""):
        self.__payment_id = payment_id
        self.__booking_id = booking_id
        self.__amount_paid = amount_paid
        self.__payment_date = payment_date
        self.__method = method

    @property
    def payment_id(self):
        return self.__payment_id

    @payment_id.setter
    def payment_id(self, value):
        self.__payment_id = value

    @property
    def booking_id(self):
        return self.__booking_id

    @booking_id.setter
    def booking_id(self, value):
        self.__booking_id = value

    @property
    def amount_paid(self):
        return self.__amount_paid

    @amount_paid.setter
    def amount_paid(self, value):
        self.__amount_paid = value

    @property
    def payment_date(self):
        return self.__payment_date

    @payment_date.setter
    def payment_date(self, value):
        self.__payment_date = value

    @property
    def method(self):
        return self.__method

    @method.setter
    def method(self, value):
        self.__method = value

    def __str__(self):
        return (
            f"[{self.__payment_id}] Booking {self.__booking_id} | "
            f"Amount: {self.__amount_paid} | {self.__payment_date} | {self.__method}"
        )
