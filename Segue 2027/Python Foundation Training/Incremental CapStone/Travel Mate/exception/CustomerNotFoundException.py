class CustomerNotFoundException(Exception):
    """Raised when a customer ID does not exist."""

    def __init__(self, customer_id):
        super().__init__(f"Customer with ID {customer_id} was not found.")
        self.customer_id = customer_id
