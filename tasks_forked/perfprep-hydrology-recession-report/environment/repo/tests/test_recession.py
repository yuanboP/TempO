
import unittest

from stagewatch import baseflow_index, is_receding, recession_constant
from stagewatch.recession import slowest_recession


class RecessionTest(unittest.TestCase):
    def test_constant_ignores_rises(self):
        self.assertEqual(recession_constant([10.0, 20.0, 10.0]), 0.5)

    def test_constant_without_falls(self):
        self.assertIsNone(recession_constant([1.0, 2.0, 3.0]))

    def test_baseflow_index(self):
        self.assertEqual(baseflow_index([2.0, 4.0]), round(2.0 / 3.0, 6))
        self.assertIsNone(baseflow_index([]))

    def test_is_receding(self):
        self.assertTrue(is_receding([9.0, 3.0]))
        self.assertFalse(is_receding([3.0]))

    def test_slowest_recession(self):
        report = {"a": {"constant": 0.5}, "b": {"constant": 0.9}, "c": {"constant": None}}
        self.assertEqual(slowest_recession(report), "b")


if __name__ == "__main__":
    unittest.main()
