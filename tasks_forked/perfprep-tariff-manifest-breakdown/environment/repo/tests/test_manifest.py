import unittest

from tariffkit.manifest import summarise_card, zone_spread

from .fixtures import sample_card


class SummaryTests(unittest.TestCase):
    def test_summary_reports_every_zone(self):
        summary = summarise_card(sample_card())
        self.assertEqual(summary.zones, ("A", "B", "C", "D", "E", "F"))
        self.assertEqual(sorted(summary.ceiling_cents), list(summary.zones))

    def test_standing_codes_are_reported(self):
        summary = summarise_card(sample_card(), ("HAZ",))
        self.assertEqual(summary.standing_codes, ("HAZ",))

    def test_standing_codes_raise_the_ceiling(self):
        plain = summarise_card(sample_card()).ceiling_cents["A"]
        loaded = summarise_card(sample_card(), ("RES",)).ceiling_cents["A"]
        self.assertEqual(loaded - plain, 3500)

    def test_zone_spread_is_positive(self):
        self.assertGreater(zone_spread(sample_card()), 0)


if __name__ == "__main__":
    unittest.main()
