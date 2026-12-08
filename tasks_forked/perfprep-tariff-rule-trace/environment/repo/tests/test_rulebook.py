import unittest

from haulage.catalog import load_rules
from haulage.rulebook import Rulebook
from haulage.rules import Rule
from haulage.shipments import Shipment


def book():
    return Rulebook(load_rules())


class QuoteTest(unittest.TestCase):
    def test_domestic_light(self):
        book_ = book()
        shipment = Shipment("R1", "US-CA", "US-NV", "ground", 10.0)
        quote = book_.quote(shipment)
        self.assertEqual(quote.code, "DOM-WEST-B1")
        self.assertEqual(quote.amount, 41.0)

    def test_band_selection(self):
        book_ = book()
        shipment = Shipment("R2", "US-CA", "US-NV", "ground", 500.0)
        self.assertEqual(book_.quote(shipment).code, "DOM-WEST-B3")

    def test_service_picks_a_different_corridor(self):
        book_ = book()
        shipment = Shipment("R3", "US-CA", "US-NV", "air", 10.0)
        self.assertEqual(book_.quote(shipment).code, "NAM-AIR-B1")

    def test_catch_all_always_quotes(self):
        book_ = book()
        shipment = Shipment("R4", "ZZ-AAA", "ZZ-BBB", "ground", 1.0)
        self.assertEqual(book_.quote(shipment).code, "CATCH-ALL-B1")

    def test_applicable_lists_lane_and_service(self):
        book_ = book()
        shipment = Shipment("R5", "US-CA", "US-NV", "ground", 10.0)
        codes = book_.applicable(shipment)
        self.assertIn("DOM-WEST-B1", codes)
        self.assertIn("CATCH-ALL-B1", codes)
        self.assertNotIn("TATL-OUT-B1", codes)

    def test_rate_batch(self):
        book_ = book()
        shipments = [
            Shipment("R6", "US-CA", "US-NV", "ground", 10.0),
            Shipment("R7", "US-NY", "GB-LND", "air", 30.0),
        ]
        codes = [q.code for q in book_.rate_batch(shipments)]
        self.assertEqual(codes, ["DOM-WEST-B1", "TATL-OUT-B2"])

    def test_add_rule_is_matchable(self):
        book_ = book()
        before = len(book_)
        book_.add_rule(
            Rule("SPOT-1", "US-CA>US-NV", "ground", 0.0, 1.0, ("US-CA", "US-NV"))
        )
        self.assertEqual(len(book_), before + 1)
        self.assertIn("SPOT-1", book_.applicable(
            Shipment("R8", "US-CA", "US-NV", "ground", 1.0)
        ))

    def test_coverage(self):
        book_ = book()
        report = book_.coverage([("US-CA", "US-NV")])
        self.assertIn("DOM-WEST-B1", report[("US-CA", "US-NV")])

    def test_empty_book(self):
        self.assertIsNone(
            Rulebook([]).quote(Shipment("R9", "US-CA", "US-NV", "ground", 1.0))
        )


if __name__ == "__main__":
    unittest.main()
