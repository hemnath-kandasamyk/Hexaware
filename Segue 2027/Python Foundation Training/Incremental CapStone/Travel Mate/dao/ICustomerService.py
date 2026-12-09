from abc import ABC, abstractmethod


class ICustomerService(ABC):
    """Contract for customer management."""

    @abstractmethod
    def register_customer(self, customer):
        """Insert a customer and return the generated customer ID."""

    @abstractmethod
    def get_customer_by_id(self, customer_id):
        """Return a Customer or raise CustomerNotFoundException."""

    @abstractmethod
    def get_all_customers(self):
        """Return a list of all customers."""

    @abstractmethod
    def update_customer(self, customer):
        """Update an existing customer. Returns True on success."""

    @abstractmethod
    def delete_customer(self, customer_id):
        """Delete a customer that has no active bookings. Returns True on success."""
