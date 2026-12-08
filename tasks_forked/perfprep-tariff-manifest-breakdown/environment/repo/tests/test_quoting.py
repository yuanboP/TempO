import unittest

from tariffkit.compiler import compile_card, price_line
from tariffkit.quoting import manifest_total, quote_shipments

from .fixtures import sample_card, sample_shipments


class QuotingTests(unittest.TestCase):
    def test_one_quote_per_shipment(self):
        quotes = quote_shipments(sample_card(), sample_shipments())
        self.assertEqual(
            [q.reference for q in quotes],
            ["MV-0001", "MV-0002", "MV-0003", "MV-0004", "MV-0005"],
        )

    def test_accessorials_lift_the_total(self):
        card = sample_card()
        shipments = sample_shipments()
        bare = quote_shipments(card, [shipments[3]])[0]
        loaded = quote_shipments(card, [type(shipments[3])("X", "B", 96, ("RES",))])[0]
        self.assertEqual(loaded.total_cents - bare.total_cents, 3500)

    def test_quote_matches_the_ladder(self):
        card = sample_card()
        shipment = sample_shipments()[1]
        tariff = compile_card(card).with_accessorials(shipment.codes)
        base, surcharge = price_line(tariff, shipment.zone, shipment.billable_kg)
        self.assertEqual(
            quote_shipments(card, [shipment])[0].total_cents, base + surcharge
        )

    def test_manifest_total(self):
        card = sample_card()
        shipments = sample_shipments()
        self.assertEqual(
            manifest_total(card, shipments),
            sum(q.total_cents for q in quote_shipments(card, shipments)),
        )

    def test_standing_codes_on_the_card_do_not_leak(self):
        shipments = [sample_shipments()[0]]
        plain = quote_shipments(sample_card(), shipments)[0]
        standing = quote_shipments(sample_card(("OVR",)), shipments)[0]
        self.assertEqual(plain.total_cents, standing.total_cents)


if __name__ == "__main__":
    unittest.main()
