import unittest

from parcelyard.depot import Depot
from parcelyard.manifest import Parcel, parse_manifest, total_weight


def sample_depot():
    depot = Depot("north")
    depot.register("alpha-express", "NA/US/ALPHA/:city/EXPRESS", "BIN-1", priority=50)
    depot.register("alpha-lot", "NA/US/ALPHA/:city/#lot", "BIN-2", priority=20)
    depot.register("alpha-any", "NA/US/ALPHA/*", "BIN-3", priority=0)
    return depot


MANIFEST = """
# barcode | address | weight
P1 | na/us/alpha/chicago/express | 120
P2 | na/us/alpha/chicago/0042    | 300
P3 | na/us/alpha/peoria/west     | 80
P4 | na/ca/alpha/toronto/express | 90
"""


class DepotTest(unittest.TestCase):
    def test_priority_order(self):
        depot = sample_depot()
        self.assertEqual(
            [r.rule_id for r in depot.rules()],
            ["alpha-express", "alpha-lot", "alpha-any"],
        )

    def test_route_picks_highest_priority(self):
        depot = sample_depot()
        hit = depot.route("na/us/alpha/chicago/express")
        self.assertEqual(hit.rule_id, "alpha-express")
        self.assertEqual(hit.bin_id, "BIN-1")
        self.assertEqual(hit.fields, {"city": "CHICAGO"})

    def test_route_falls_through(self):
        depot = sample_depot()
        self.assertEqual(depot.route("na/us/alpha/peoria/west").rule_id, "alpha-any")
        self.assertIsNone(depot.route("na/ca/alpha/toronto/express"))

    def test_duplicate_rule_id(self):
        depot = sample_depot()
        with self.assertRaises(ValueError):
            depot.register("alpha-any", "NA/US/BRAVO/*", "BIN-9")

    def test_bin_loads_and_unroutable(self):
        depot = sample_depot()
        parcels = parse_manifest(MANIFEST)
        self.assertEqual(total_weight(parcels), 590)
        self.assertEqual(depot.bin_loads(parcels), {"BIN-1": 1, "BIN-2": 1, "BIN-3": 1})
        self.assertEqual(depot.unroutable(parcels), ["P4"])

    def test_bins(self):
        self.assertEqual(sample_depot().bins(), ("BIN-1", "BIN-2", "BIN-3"))

    def test_explain_spec(self):
        depot = sample_depot()
        self.assertEqual(
            depot.explain_spec("NA/US/:state/*", "na/us/bravo/omaha"),
            {"state": "BRAVO", "tail": "OMAHA"},
        )

    def test_parcel_defaults(self):
        self.assertEqual(Parcel("P9", "na/us/alpha").weight_g, 0)


if __name__ == "__main__":
    unittest.main()
