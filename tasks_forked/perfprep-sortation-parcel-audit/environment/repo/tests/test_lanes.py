import unittest

from depot.lanes import assign_lane, lane_loads, sort_batch, spill_tags
from depot.parcels import Parcel
from depot.profiles import declared_lanes, ruleset_for
from depot.yard import demo_yard


def batch():
    return [
        Parcel("p1", "overnight", 900, "NR2 4KK"),
        Parcel("p2", "overnight", 1800, "SW1 1AA"),
        Parcel("p3", "ground", 4000, "WV10 9AA"),
        Parcel("p4", "ground", 9000, "ZZ9 9ZZ"),
        Parcel("p5", "bulk", 20000, "LS1 1AA"),
        Parcel("p6", "returns", 400, "NR1 1AA", declared_value=2500),
        Parcel("p7", "ground", 40000, "WV10 9AA"),
        Parcel("p8", "bulk", 300, "LS1 1AA", fragile=True),
    ]


class ProfileTests(unittest.TestCase):
    def test_class_rules_appended_to_base(self):
        rs = ruleset_for(demo_yard(), "overnight")
        names = sorted(r.name for r in rs.rules)
        self.assertEqual(names, ["air-north", "air-rest", "glass", "oversize", "valuables"])

    def test_unknown_class_gets_base_only(self):
        rs = ruleset_for(demo_yard(), "bulk")
        self.assertIn("bulk-pallet", [r.name for r in rs.rules])

    def test_declared_lanes(self):
        lanes = declared_lanes(demo_yard())
        self.assertIn("SPILL", lanes)
        self.assertIn("PLT", lanes)


class AssignTests(unittest.TestCase):
    def test_single(self):
        rs = ruleset_for(demo_yard(), "overnight")
        self.assertEqual(assign_lane(rs, batch()[0]), ("AIR1", "air-north"))

    def test_sort_batch(self):
        got = sort_batch(demo_yard(), batch())
        self.assertEqual(got["AIR1"], ["p1"])
        self.assertEqual(got["MANUAL"], ["p7"])
        self.assertEqual(got["PLT"], ["p5"])
        self.assertEqual(got["PAD"], ["p8"])

    def test_loads(self):
        loads = lane_loads(demo_yard(), batch())
        self.assertEqual(loads["MANUAL"], 40000)
        self.assertEqual(loads["AIR1"], 900)

    def test_spill(self):
        self.assertEqual(spill_tags(demo_yard(), batch()), ["p4"])

    def test_empty_batch(self):
        self.assertEqual(sort_batch(demo_yard(), []), {})


if __name__ == "__main__":
    unittest.main()
