class Customer:
    """A customer of Wayfarer Journeys."""

    def __init__(self, customer_id=0, first_name="", last_name="", email="", passport_number=""):
        self.__customer_id = customer_id
        self.__first_name = first_name
        self.__last_name = last_name
        self.__email = email
        self.__passport_number = passport_number

    @property
    def customer_id(self):
        return self.__customer_id

    @customer_id.setter
    def customer_id(self, value):
        self.__customer_id = value

    @property
    def first_name(self):
        return self.__first_name

    @first_name.setter
    def first_name(self, value):
        self.__first_name = value

    @property
    def last_name(self):
        return self.__last_name

    @last_name.setter
    def last_name(self, value):
        self.__last_name = value

    @property
    def email(self):
        return self.__email

    @email.setter
    def email(self, value):
        self.__email = value

    @property
    def passport_number(self):
        return self.__passport_number

    @passport_number.setter
    def passport_number(self, value):
        self.__passport_number = value

    def __str__(self):
        return (
            f"[{self.__customer_id}] {self.__first_name} {self.__last_name} | "
            f"{self.__email} | Passport: {self.__passport_number}"
        )
