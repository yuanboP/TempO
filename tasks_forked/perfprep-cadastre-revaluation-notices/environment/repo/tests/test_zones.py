import unittest

from cadastre.fixtures import sample_zones
from cadastre.zones import BAND_LETTERS, ZoneRule, ZoneTable, band_letter


class ZoneTableTests(unittest.TestCase):
    def test_longest_prefix_wins(self):
        zones = sample_zones()
        self.assertEqual(zones.rule_for("R1A").prefix, "R1")
        self.assertEqual(zones.rule_for("A1A").prefix, "A")
        self.assertEqual(zones.rule_for("Z9Z").prefix, "")

    def test_compiled_is_ordered_by_specificity(self):
        prefixes = [rule.prefix for rule in sample_zones().compiled()]
        self.assertEqual(prefixes[0][:1], "C")
        self.assertEqual(prefixes[-1], "")

    def test_compiled_rejects_unordered_ceilings(self):
        table = ZoneTable([ZoneRule("R", 1.0, (5, 4, 3, 2, 1, 0))])
        with self.assertRaises(ValueError):
            table.compiled()

    def test_band_letter_walks_the_ladder(self):
        rule = ZoneRule("R", 1.0, (100, 200, 300, 400, 500, 600))
        self.assertEqual(band_letter(rule, 50), "A")
        self.assertEqual(band_letter(rule, 250), "C")
        self.assertEqual(band_letter(rule, 9999), BAND_LETTERS[-1])


if __name__ == "__main__":
    unittest.main()
