import unittest
import uuid

from dao.CustomerServiceImpl import CustomerServiceImpl
from entity.Customer import Customer
from exception.CustomerNotFoundException import CustomerNotFoundException
from exception.DuplicateRecordException import DuplicateRecordException
from util.DBConnUtil import DBConnUtil


def execute(sql, params=()):
    connection = DBConnUtil.get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(sql, params)
        connection.commit()
    finally:
        connection.close()


class TestCustomer(unittest.TestCase):
    """Customer registration, lookup and uniqueness rules."""

    def setUp(self):
        tag = uuid.uuid4().hex[:10]
        self.service = CustomerServiceImpl()
        self.created_ids = []
        self.customer = Customer(
            first_name="Test",
            last_name="Customer",
            email=f"test.customer.{tag}@example.com",
            passport_number=f"T{tag.upper()[:9]}",
        )

    def tearDown(self):
        for customer_id in self.created_ids:
            execute("DELETE FROM Customer WHERE CustomerID = ?", customer_id)

    def _register(self):
        customer_id = self.service.register_customer(self.customer)
        self.created_ids.append(customer_id)
        return customer_id

    def test_register_customer_succeeds(self):
        customer_id = self._register()
        self.assertGreater(customer_id, 0)

        loaded = self.service.get_customer_by_id(customer_id)
        self.assertEqual(loaded.email, self.customer.email)
        self.assertEqual(loaded.passport_number, self.customer.passport_number)

    def test_duplicate_email_is_rejected(self):
        self._register()

        duplicate = Customer(
            first_name="Other",
            last_name="Person",
            email=self.customer.email,
            passport_number=f"D{uuid.uuid4().hex[:9].upper()}",
        )
        with self.assertRaises(DuplicateRecordException):
            self.service.register_customer(duplicate)

    def test_unknown_customer_raises(self):
        with self.assertRaises(CustomerNotFoundException):
            self.service.get_customer_by_id(987654321)

    def test_update_customer(self):
        customer_id = self._register()
        self.customer.first_name = "Updated"
        self.customer.email = f"updated.{customer_id}@example.com"

        self.assertTrue(self.service.update_customer(self.customer))

        loaded = self.service.get_customer_by_id(customer_id)
        self.assertEqual(loaded.first_name, "Updated")
        self.assertEqual(loaded.email, self.customer.email)

    def test_delete_customer(self):
        customer_id = self._register()
        self.assertTrue(self.service.delete_customer(customer_id))
        self.created_ids.remove(customer_id)

        with self.assertRaises(CustomerNotFoundException):
            self.service.get_customer_by_id(customer_id)
