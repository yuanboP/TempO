import unittest

from ropewalk.coil import Coil
from ropewalk.order import WorkOrder


class WorkOrderTests(unittest.TestCase):
    def test_inspect_uses_bound_spec(self):
        order = WorkOrder("WO-9", "S:1-3/Z:4", fathoms=12)
        self.assertEqual(order.fathoms, 12.0)
        self.assertTrue(order.inspect(Coil(["S2", "Z4"])))
        self.assertFalse(order.inspect(Coil(["S2", "Z3"])))

    def test_rejects_non_positive_fathoms(self):
        with self.assertRaises(ValueError):
            WorkOrder("WO-0", "S:1", fathoms=0)


if __name__ == "__main__":
    unittest.main()
