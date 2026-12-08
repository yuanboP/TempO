import unittest

from depot.parcels import Parcel
from depot.reports import exception_list, manifest, rule_usage
from depot.yard import demo_yard

BATCH = [
    Parcel("a1", "overnight", 900, "NR2 4KK"),
    Parcel("a2", "ground", 60000, "WV10 9AA"),
    Parcel("a3", "returns", 100, "LS1 1AA", declared_value=90000),
    Parcel("a4", "ground", 9000, "ZZ9 9ZZ"),
]


class ManifestTests(unittest.TestCase):
    def test_sorted_pairs(self):
        self.assertEqual(
            manifest(demo_yard(), BATCH),
            [("AIR1", "a1"), ("MANUAL", "a2"), ("SPILL", "a4"), ("VAULT", "a3")],
        )

    def test_exceptions(self):
        self.assertEqual(
            exception_list(demo_yard(), BATCH),
            [("a2", "MANUAL", "oversize"), ("a3", "VAULT", "valuables")],
        )

    def test_rule_usage(self):
        counts = rule_usage(demo_yard(), BATCH)
        self.assertEqual(counts["oversize"], 1)
        self.assertEqual(counts["-"], 1)


if __name__ == "__main__":
    unittest.main()
