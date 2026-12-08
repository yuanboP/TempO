import unittest

from zonecast.loader import SheetError, load_sheet, read_rule

from .sheets import SITE


class ReadRuleTests(unittest.TestCase):
    def test_defaults(self):
        rule = read_rule({"pattern": "north/**", "handler": "h"})
        self.assertEqual(rule.channel, "default")
        self.assertEqual(rule.note, "")
        self.assertIsNone(rule.example)

    def test_missing_fields(self):
        with self.assertRaises(SheetError):
            read_rule({"pattern": "north/**"})
        with self.assertRaises(SheetError):
            read_rule({"handler": "h"})

    def test_unknown_keys(self):
        with self.assertRaises(SheetError):
            read_rule({"pattern": "north/**", "handler": "h", "colour": "red"})

    def test_unusable_pattern(self):
        with self.assertRaises(SheetError):
            read_rule({"pattern": "north/**/valve", "handler": "h"})


class LoadSheetTests(unittest.TestCase):
    def test_loads_the_site(self):
        registry = load_sheet(SITE)
        self.assertEqual(len(registry), 6)
        self.assertEqual(registry.channels(), ["control", "telemetry"])

    def test_needs_rules(self):
        with self.assertRaises(SheetError):
            load_sheet({})

    def test_example_must_be_claimed_by_its_own_rule(self):
        bad = {
            "rules": [
                {
                    "pattern": "north/:riser/valve/:point",
                    "handler": "valves",
                    "example": "south/riser-1/valve/02",
                }
            ]
        }
        with self.assertRaises(SheetError):
            load_sheet(bad)


if __name__ == "__main__":
    unittest.main()
