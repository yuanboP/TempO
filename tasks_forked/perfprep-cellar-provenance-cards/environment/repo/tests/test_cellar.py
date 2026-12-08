import unittest

from cellar import Bottle, Cellar, Rack, RackSet, rolling_seal
from cellar import lookup
from cellar.seals import SealBook


def demo_rackset():
    north = Rack(
        "N1",
        [
            Bottle("BX-0001", 2016, "cabernet"),
            Bottle("BX-0002", 2018, "merlot"),
            Bottle("BX-0003", 2011, "syrah", 1500),
        ],
        aisle="north",
    )
    south = Rack(
        "S4",
        [
            Bottle("BX-0100", 2019, "riesling"),
            Bottle("BX-0101", 2020, "gruner"),
        ],
        aisle="south",
    )
    empty = Rack("S9", [], aisle="south")
    return RackSet([north, south, empty])


class RackTests(unittest.TestCase):
    def test_positions_and_codes(self):
        rack = demo_rackset().rack("N1")
        self.assertEqual(rack.codes(), ["BX-0001", "BX-0002", "BX-0003"])
        self.assertEqual(rack.position_of("BX-0002"), 2)
        self.assertIsNone(rack.position_of("nope"))

    def test_add_bumps_revision(self):
        rack = Rack("Z1")
        self.assertEqual(rack.revision, 0)
        rack.add(Bottle("BX-9", 2000, "pinot"))
        self.assertEqual(rack.revision, 1)
        self.assertTrue(rack.remove("BX-9"))
        self.assertEqual(rack.revision, 2)
        self.assertFalse(rack.remove("BX-9"))

    def test_rackset_walk_order(self):
        rs = demo_rackset()
        self.assertEqual(rs.rack_ids(), ["N1", "S4", "S9"])
        self.assertEqual(rs.bottle_count(), 5)
        with self.assertRaises(KeyError):
            rs.rack("missing")


class SealTests(unittest.TestCase):
    def test_seal_depends_on_order(self):
        a = Bottle("BX-1", 2001, "gamay")
        b = Bottle("BX-2", 2002, "gamay")
        self.assertNotEqual(rolling_seal([a, b]), rolling_seal([b, a]))

    def test_empty_rack_seal_is_stable(self):
        self.assertEqual(rolling_seal([]), rolling_seal([]))

    def test_book_returns_same_seal_and_tracks_revision(self):
        rack = demo_rackset().rack("N1")
        book = SealBook()
        first = book.seal_of(rack)
        self.assertEqual(first, book.seal_of(rack))
        self.assertEqual(book.size(), 1)
        rack.add(Bottle("BX-0004", 2015, "malbec"))
        self.assertNotEqual(first, book.seal_of(rack))
        self.assertEqual(book.size(), 2)
        book.forget("N1")
        self.assertEqual(book.size(), 0)


class LookupTests(unittest.TestCase):
    def test_locate(self):
        rs = demo_rackset()
        self.assertEqual(lookup.locate(rs, "BX-0101"), ("S4", 2))
        with self.assertRaises(KeyError):
            lookup.locate(rs, "BX-????")

    def test_seal_at_matches_rolling_seal(self):
        rs = demo_rackset()
        self.assertEqual(
            lookup.seal_at(rs, "BX-0002"), rolling_seal(rs.rack("N1").bottles)
        )

    def test_codes_in_aisle(self):
        rs = demo_rackset()
        self.assertEqual(lookup.codes_in_aisle(rs, "south"), ["BX-0100", "BX-0101"])


class CellarTests(unittest.TestCase):
    def setUp(self):
        self.cellar = Cellar(demo_rackset())

    def test_rack_seal_matches_direct_fold(self):
        expected = rolling_seal(self.cellar.rack("N1").bottles)
        self.assertEqual(self.cellar.rack_seal("N1"), expected)
        self.assertTrue(self.cellar.verify_rack("N1", expected))
        self.assertFalse(self.cellar.verify_rack("N1", "rs1:00000000"))

    def test_spot_check(self):
        seal = self.cellar.rack_seal("S4")
        self.assertTrue(self.cellar.spot_check("BX-0100", seal))
        self.assertFalse(self.cellar.spot_check("BX-0100", "rs1:deadbeef"))

    def test_export_rack(self):
        exported = self.cellar.export_rack("S4")
        self.assertEqual(exported["rack_id"], "S4")
        self.assertEqual(exported["aisle"], "south")
        self.assertEqual(len(exported["bottles"]), 2)
        self.assertEqual(exported["seal"], self.cellar.rack_seal("S4"))

    def test_audit_manifest(self):
        lines = self.cellar.audit_manifest()
        self.assertEqual([l["rack_id"] for l in lines], ["N1", "S4", "S9"])
        self.assertEqual([l["count"] for l in lines], [3, 2, 0])
        self.assertEqual(lines[0]["seal"], self.cellar.rack_seal("N1"))

    def test_aisle_digest(self):
        digest = self.cellar.aisle_digest("south")
        self.assertEqual(sorted(digest), ["S4", "S9"])

    def test_shelve_changes_seal(self):
        before = self.cellar.rack_seal("S4")
        self.cellar.shelve("S4", Bottle("BX-0102", 2021, "chenin"))
        self.assertNotEqual(before, self.cellar.rack_seal("S4"))

    def test_reseal(self):
        self.assertEqual(self.cellar.reseal("N1"), self.cellar.rack_seal("N1"))

    def test_where_is(self):
        self.assertEqual(self.cellar.where_is("BX-0003"), ("N1", 3))


if __name__ == "__main__":
    unittest.main()
