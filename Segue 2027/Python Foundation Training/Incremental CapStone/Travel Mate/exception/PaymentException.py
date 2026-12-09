class PaymentException(Exception):
    """Raised for payment problems such as overpayment or paying a cancelled booking."""

    def __init__(self, message="The payment could not be processed."):
        super().__init__(message)
