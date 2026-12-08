import unittest

from crucible import PlanSession, load_order
from crucible.orders import BadOrder

PAYLOAD = {
    "ref": "M-8801",
    "vendor": "northforge",
    "items": [
        {"code": "NF-118", "batches": 2},
        {"code": "NF-402", "batches": 1},
        {"code": "NF-310", "batches": 4},
        {"code": "NF-118", "batches": 3},
    ],
}


class SessionTest(unittest.TestCase):
    def setUp(self):
        self.order = load_order(PAYLOAD)
        self.session = PlanSession("Ellis Road")

    def test_charge_plan(self):
        self.assertEqual(
            self.session.charge_plan(self.order),
            [("NF-118", 3605.0), ("NF-402", 1947.5),
             ("NF-310", 2680.0), ("NF-118", 5407.5)])

    def test_bench_card(self):
        self.assertEqual(self.session.bench_card(self.order), [
            "NF-118 Northforge Grey 118 - liquidus 1218C - iron",
            "NF-310 Northforge Silumin 310 - liquidus 611C - light",
            "NF-402 Northforge Tool 402 - liquidus 1425C - steel",
        ])

    def test_pour_summary(self):
        self.assertEqual(self.session.pour_summary(self.order),
                         "M-8801: 10 batches, tap at 1425C")

    def test_families(self):
        self.assertEqual(self.session.families(self.order),
                         {"iron": 5, "steel": 1, "light": 4})

    def test_book_is_shared(self):
        first = self.session.grade_book("northforge")
        self.assertIs(first, self.session.grade_book("northforge"))

    def test_bad_order(self):
        with self.assertRaises(BadOrder):
            load_order({"ref": "M-1", "vendor": "caldera", "items": []})


if __name__ == "__main__":
    unittest.main()
