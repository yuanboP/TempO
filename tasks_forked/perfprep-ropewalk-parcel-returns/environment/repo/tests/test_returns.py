import unittest

from hawser.returns import ReturnBin
from hawser.types import Yarn


class ReturnBinTests(unittest.TestCase):
    def test_accept_and_waiting(self):
        bin_ = ReturnBin()
        y = Yarn("ret-1", "sisal", 88)
        self.assertEqual(bin_.accept(y, "serving worn"), 1)
        waiting = bin_.waiting()
        self.assertEqual(len(waiting), 1)
        self.assertEqual(waiting[0][0].tag, "ret-1")
        self.assertEqual(waiting[0][1], "serving worn")

    def test_pull_by_tag(self):
        bin_ = ReturnBin()
        bin_.accept(Yarn("ret-2", "coir", 90), "kinked")
        bin_.accept(Yarn("ret-3", "coir", 91), "wet")
        taken = bin_.pull("ret-2")
        self.assertEqual(taken[0].tag, "ret-2")
        self.assertEqual(len(bin_.waiting()), 1)
        self.assertIsNone(bin_.pull("missing"))

    def test_reason_required(self):
        bin_ = ReturnBin()
        with self.assertRaises(ValueError):
            bin_.accept(Yarn("ret-4", "hemp", 100), "   ")

    def test_clear(self):
        bin_ = ReturnBin()
        bin_.accept(Yarn("ret-5", "hemp", 100), "done")
        bin_.clear()
        self.assertEqual(bin_.waiting(), [])


if __name__ == "__main__":
    unittest.main()
