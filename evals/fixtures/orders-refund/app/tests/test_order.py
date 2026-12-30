import unittest
from datetime import UTC, datetime

from app.orders.domain.exceptions import OrderAlreadyPaidError
from app.orders.domain.order import Order


class PayOrder(unittest.TestCase):
    def test_an_order_is_paid_one_time(self):
        order = Order(id=1, email="ana@example.com", cents=500)
        order.pay("pay_1", datetime(2026, 11, 2, tzinfo=UTC))
        self.assertEqual((order.status, order.payment_id), ("paid", "pay_1"))
        with self.assertRaises(OrderAlreadyPaidError):
            order.pay("pay_2", datetime(2026, 11, 3, tzinfo=UTC))
