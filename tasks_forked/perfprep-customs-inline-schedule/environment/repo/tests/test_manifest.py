import unittest

from tariff import Engine
from tariff import audit, manifest


ROWS = [
    {"reference": "A1", "schedule": "GARMENTS", "declared_value": 100,
     "origin": "US"},
    {"reference": "A2", "schedule": "GARMENTS", "declared_value": 200,
     "origin": "KR"},
    {"reference": "B1", "schedule": "ELECTRONICS", "declared_value": 500,
     "contains_battery": "no"},
]


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.engine = Engine()

    def test_group(self):
        grouped = manifest.group_by_schedule(ROWS)
        self.assertEqual(sorted(grouped), ["ELECTRONICS", "GARMENTS"])

    def test_assess_manifest_references(self):
        out = manifest.assess_manifest(self.engine, ROWS)
        self.assertEqual([ref for ref, _ in out], ["B1", "A1", "A2"])

    def test_duty_total(self):
        self.assertEqual(manifest.duty_total(self.engine, ROWS), 32.5)

    def test_breakdown(self):
        self.assertEqual(
            manifest.schedule_breakdown(self.engine, ROWS),
            {"GARMENTS": 12.5, "ELECTRONICS": 20.0})


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.engine = Engine()

    def test_program_stamp(self):
        stamp = audit.program_stamp(self.engine, "ELECTRONICS")
        self.assertEqual(stamp["title"], "ELECTRONICS")
        self.assertEqual(len(stamp["stamp"]), 16)

    def test_registry_stamps(self):
        self.assertEqual(len(audit.registry_stamps(self.engine)), 3)

    def test_drift(self):
        filed = self.engine.registry.source_for("ELECTRONICS")
        self.assertFalse(audit.drifted(self.engine, "ELECTRONICS", filed))
        self.assertTrue(
            audit.drifted(self.engine, "ELECTRONICS",
                          filed.replace("base 4.0%", "base 9.0%")))


if __name__ == "__main__":
    unittest.main()
