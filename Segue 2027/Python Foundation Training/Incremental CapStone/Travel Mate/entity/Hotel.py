from decimal import Decimal


class Hotel:
    """A hotel with rooms available for booking."""

    def __init__(self, hotel_id=0, hotel_name="", city="", rooms_available=0,
                 price_per_night=Decimal("0.00")):
        self.__hotel_id = hotel_id
        self.__hotel_name = hotel_name
        self.__city = city
        self.__rooms_available = rooms_available
        self.__price_per_night = price_per_night

    @property
    def hotel_id(self):
        return self.__hotel_id

    @hotel_id.setter
    def hotel_id(self, value):
        self.__hotel_id = value

    @property
    def hotel_name(self):
        return self.__hotel_name

    @hotel_name.setter
    def hotel_name(self, value):
        self.__hotel_name = value

    @property
    def city(self):
        return self.__city

    @city.setter
    def city(self, value):
        self.__city = value

    @property
    def rooms_available(self):
        return self.__rooms_available

    @rooms_available.setter
    def rooms_available(self, value):
        self.__rooms_available = value

    @property
    def price_per_night(self):
        return self.__price_per_night

    @price_per_night.setter
    def price_per_night(self, value):
        self.__price_per_night = value

    def __str__(self):
        return (
            f"[{self.__hotel_id}] {self.__hotel_name} | {self.__city} | "
            f"Rooms: {self.__rooms_available} | Per night: {self.__price_per_night}"
        )
