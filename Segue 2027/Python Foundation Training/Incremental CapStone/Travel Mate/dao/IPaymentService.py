from abc import ABC, abstractmethod


class IPaymentService(ABC):
    """Contract for payments and revenue reporting."""

    @abstractmethod
    def make_payment(self, booking_id, amount, method):
        """Record a payment and auto-confirm the booking when fully paid."""

    @abstractmethod
    def get_payments_by_booking(self, booking_id):
        """Return the payment history for a booking."""

    @abstractmethod
    def get_balance_due(self, booking_id):
        """Return TotalAmount minus the sum of payments."""

    @abstractmethod
    def get_total_revenue(self):
        """Return the sum of all payments."""
