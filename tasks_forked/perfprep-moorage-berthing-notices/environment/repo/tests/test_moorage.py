import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from moorage.billing import nightly_charges
from moorage.feed import HarbourFeed
from moorage.harbour import Harbour, UnknownBerth, Vessel, resolve_berth
from moorage.manifest import daily_manifest, pier_load
from moorage.registry import BerthRegistry
from moorage.relocation import follow_relocation, relocation_chain

ROWS = [
    ("N1", "North", 4.0, None, False),
    ("N2", "North", 3.2, "N1", False),
    ("N3", "North", 2.5, "N2", False),
    ("S1", "South", 5.0, None, False),
    ("S2", "South", 2.0, None, True),
    ("C1", "Careening", 1.5, None, False),
    ("X1", "North", 3.0, "GONE", False),
]


def sample_harbour():
    feed = HarbourFeed(ROWS)
    queue = [
        Vessel("MIRA", "N3", 2.1, 12.0),
        Vessel("ODIN", "S1", 4.4, 20.0),
        Vessel("PIKA", "S2", 1.2, 8.0),
        Vessel("QUIN", "X1", 1.0, 9.0),
        Vessel("ROVE", "C1", 1.4, 6.0),
    ]
    return Harbour(feed, queue, tide_m=0.4)


class RelocationTests(unittest.TestCase):
    def test_follows_chain(self):
        records = {r.berth_id: r for r in HarbourFeed(ROWS).fetch_all()}
        self.assertEqual(follow_relocation(records, "N3").berth_id, "N1")

    def test_missing_target(self):
        records = {r.berth_id: r for r in HarbourFeed(ROWS).fetch_all()}
        self.assertIsNone(follow_relocation(records, "GONE"))
        self.assertIsNone(follow_relocation(records, "X1"))

    def test_chain_listing(self):
        records = {r.berth_id: r for r in HarbourFeed(ROWS).fetch_all()}
        self.assertEqual(relocation_chain(records, "N3"), ["N3", "N2", "N1"])


class RegistryTests(unittest.TestCase):
    def test_table_is_reused(self):
        feed = HarbourFeed(ROWS)
        registry = BerthRegistry(feed)
        first = registry.by_id()
        self.assertIs(first, registry.by_id())
        self.assertEqual(registry.generation, 1)

    def test_invalidate_rebuilds(self):
        feed = HarbourFeed(ROWS)
        registry = BerthRegistry(feed)
        registry.by_id()
        registry.invalidate()
        registry.by_id()
        self.assertEqual(registry.generation, 2)

    def test_berths_on(self):
        registry = BerthRegistry(HarbourFeed(ROWS))
        self.assertEqual(registry.berths_on("Careening"), ["C1"])


class DeskTests(unittest.TestCase):
    def test_resolve(self):
        harbour = sample_harbour()
        self.assertEqual(resolve_berth(harbour, "N3").berth_id, "N1")

    def test_resolve_unknown(self):
        harbour = sample_harbour()
        with self.assertRaises(UnknownBerth):
            resolve_berth(harbour, "X1")

    def test_confirm_rejects_out_of_service(self):
        harbour = sample_harbour()
        with self.assertRaises(UnknownBerth):
            harbour.confirm_booking(Vessel("PIKA", "S2", 1.2))
        self.assertEqual(harbour.confirm_booking(Vessel("MIRA", "N3", 2.1)), "N1")


class ManifestTests(unittest.TestCase):
    def test_rows(self):
        rows = daily_manifest(sample_harbour())
        self.assertEqual(rows[0], ("MIRA", "N1", "North"))
        self.assertEqual(rows[2], ("PIKA", None, "holding"))
        self.assertEqual(rows[3], ("QUIN", None, "holding"))

    def test_pier_load(self):
        self.assertEqual(
            pier_load(sample_harbour()), {"North": 1, "South": 1, "Careening": 1}
        )


class BillingTests(unittest.TestCase):
    def test_charges(self):
        charges = nightly_charges(sample_harbour())
        self.assertEqual(charges["MIRA"], 37.2)
        self.assertNotIn("PIKA", charges)
        self.assertNotIn("QUIN", charges)


if __name__ == "__main__":
    unittest.main()
