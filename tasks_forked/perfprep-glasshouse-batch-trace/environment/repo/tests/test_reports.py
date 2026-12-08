import unittest

from glasshouse import audit, preview
from glasshouse.presets import house_book
from glasshouse.readings import from_rows

ROWS = [
    ("r1", "1", "bay.1|dry", 21.0, 30.0),
    ("r2", "2", "BAY.2|bright", 24.0, 55.0),
    ("r3", "3", "bay.3|warm", 27.0, 60.0),
    ("r4", "3", "bay.3|warm|vented", 27.0, 60.0),
    ("r5", "-", "sensor.fault", 0.0, 0.0),
]


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.book = house_book()
        self.readings = from_rows(ROWS)

    def test_firing_counts(self):
        counts = audit.firing_counts(self.book, self.readings)
        self.assertEqual(counts["log-everything"], 4)
        self.assertEqual(counts["vent-warm"], 1)
        self.assertEqual(counts["alarm-sensor"], 1)

    def test_idle_rules(self):
        self.assertEqual(
            audit.idle_rules(self.book, self.readings),
            ["heat-cold", "circulate-still"],
        )

    def test_busiest_zone(self):
        self.assertEqual(audit.busiest_zone(self.book, self.readings), "journal")


class PreviewTests(unittest.TestCase):
    def setUp(self):
        self.book = house_book()

    def test_shipped_samples_all_match(self):
        self.assertEqual(preview.sample_check(self.book), [])

    def test_zone_summary(self):
        summary = preview.zone_summary(self.book)
        self.assertEqual(summary["vents"], ["vent-warm"])
        self.assertEqual(summary["alarms"], ["alarm-sensor"])

    def test_action_table(self):
        table = preview.action_table(self.book)
        self.assertEqual(len(table), len(self.book))
        self.assertEqual(table[0], ("vent-warm", "vents", "open", "bay.* {warm,hot} !vented"))


if __name__ == "__main__":
    unittest.main()
