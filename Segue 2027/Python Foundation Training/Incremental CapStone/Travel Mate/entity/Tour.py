from decimal import Decimal


class Tour:
    """A guided tour with slots available for booking."""

    def __init__(self, tour_id=0, tour_name="", city="", slots_available=0,
                 price=Decimal("0.00")):
        self.__tour_id = tour_id
        self.__tour_name = tour_name
        self.__city = city
        self.__slots_available = slots_available
        self.__price = price

    @property
    def tour_id(self):
        return self.__tour_id

    @tour_id.setter
    def tour_id(self, value):
        self.__tour_id = value

    @property
    def tour_name(self):
        return self.__tour_name

    @tour_name.setter
    def tour_name(self, value):
        self.__tour_name = value

    @property
    def city(self):
        return self.__city

    @city.setter
    def city(self, value):
        self.__city = value

    @property
    def slots_available(self):
        return self.__slots_available

    @slots_available.setter
    def slots_available(self, value):
        self.__slots_available = value

    @property
    def price(self):
        return self.__price

    @price.setter
    def price(self, value):
        self.__price = value

    def __str__(self):
        return (
            f"[{self.__tour_id}] {self.__tour_name} | {self.__city} | "
            f"Slots: {self.__slots_available} | Price: {self.__price}"
        )
