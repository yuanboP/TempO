import unittest

from greenhouse.controller import IrrigationController
from tests.common import bench


class ControllerTest(unittest.TestCase):
    def test_reconcile_line_prefix(self):
        zones, registry = bench(6)
        lines = IrrigationController(registry, zones).reconcile()
        self.assertEqual(len(lines), 6)
        self.assertTrue(lines[0].startswith("bed-00 manifold=A duty="))
        self.assertTrue(lines[1].startswith("bed-01 manifold=B duty="))

    def test_duty_is_bounded(self):
        zones, registry = bench(9)
        for line in IrrigationController(registry, zones).reconcile():
            duty = int(line.split("duty=")[1].split()[0])
            self.assertTrue(5 <= duty <= 100)

    def test_digest(self):
        zones, registry = bench(8)
        self.assertEqual(IrrigationController(registry, zones).digest()[0], "A: bed-00,bed-04")

    def test_due_list_empty_early(self):
        zones, registry = bench(4)
        self.assertEqual(IrrigationController(registry, zones).due_list(0), [])


if __name__ == "__main__":
    unittest.main()
