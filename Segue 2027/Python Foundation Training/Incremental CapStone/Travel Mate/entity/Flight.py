from decimal import Decimal


class Flight:
    """A scheduled flight with seats available for booking."""

    def __init__(self, flight_id=0, flight_number="", origin="", destination="",
                 departure_time=None, seats_available=0, price=Decimal("0.00")):
        self.__flight_id = flight_id
        self.__flight_number = flight_number
        self.__origin = origin
        self.__destination = destination
        self.__departure_time = departure_time
        self.__seats_available = seats_available
        self.__price = price

    @property
    def flight_id(self):
        return self.__flight_id

    @flight_id.setter
    def flight_id(self, value):
        self.__flight_id = value

    @property
    def flight_number(self):
        return self.__flight_number

    @flight_number.setter
    def flight_number(self, value):
        self.__flight_number = value

    @property
    def origin(self):
        return self.__origin

    @origin.setter
    def origin(self, value):
        self.__origin = value

    @property
    def destination(self):
        return self.__destination

    @destination.setter
    def destination(self, value):
        self.__destination = value

    @property
    def departure_time(self):
        return self.__departure_time

    @departure_time.setter
    def departure_time(self, value):
        self.__departure_time = value

    @property
    def seats_available(self):
        return self.__seats_available

    @seats_available.setter
    def seats_available(self, value):
        self.__seats_available = value

    @property
    def price(self):
        return self.__price

    @price.setter
    def price(self, value):
        self.__price = value

    def __str__(self):
        return (
            f"[{self.__flight_id}] {self.__flight_number} {self.__origin} -> {self.__destination} | "
            f"Departs: {self.__departure_time} | Seats: {self.__seats_available} | "
            f"Price: {self.__price}"
        )
