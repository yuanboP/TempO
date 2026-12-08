import unittest

from depot.parcels import Parcel, normalise_postcode
from depot.rules import Rule, RuleSet, build_matcher


class NormaliseTests(unittest.TestCase):
    def test_strips_and_upcases(self):
        self.assertEqual(normalise_postcode("nr2 4kk"), "NR24KK")

    def test_district(self):
        p = Parcel("t1", "ground", 100, "wv10 9aa")
        self.assertEqual(p.district, "WV1")


class ParcelTests(unittest.TestCase):
    def test_rejects_unknown_class(self):
        with self.assertRaises(ValueError):
            Parcel("t2", "airmail", 10, "NR1")

    def test_rejects_negative_weight(self):
        with self.assertRaises(ValueError):
            Parcel("t3", "ground", -1, "NR1")


class MatcherTests(unittest.TestCase):
    def setUp(self):
        self.rs = RuleSet(
            "demo",
            (
                Rule("heavy", "weight_g", "gt", 1000, "BIG", priority=10),
                Rule("north", "district", "prefix", "NR", "NTH", priority=20),
            ),
            "SPILL",
        )

    def test_priority_order(self):
        match = build_matcher(self.rs)
        lane, rule = match(Parcel("a", "ground", 5000, "NR1 1AA"))
        self.assertEqual((lane, rule), ("BIG", "heavy"))

    def test_fallback(self):
        match = build_matcher(self.rs)
        self.assertEqual(match(Parcel("b", "ground", 5, "ZZ9 9ZZ")), ("SPILL", None))

    def test_matcher_is_reused(self):
        self.assertIs(self.rs.matcher(), self.rs.matcher())

    def test_duplicate_names_rejected(self):
        bad = RuleSet(
            "bad",
            (
                Rule("x", "weight_g", "gt", 1, "A"),
                Rule("x", "weight_g", "gt", 2, "B"),
            ),
            "SPILL",
        )
        with self.assertRaises(ValueError):
            bad.matcher()

    def test_unknown_operator(self):
        with self.assertRaises(ValueError):
            Rule("y", "weight_g", "between", 1, "A")

    def test_lanes(self):
        self.assertEqual(self.rs.lanes(), ("BIG", "NTH", "SPILL"))


if __name__ == "__main__":
    unittest.main()
