import unittest

from apiary.enrolment import enrol_season, enrol_yard
from apiary.manifest import render_manifest, render_run
from apiary.model import Relocation, Season, Yard
from apiary.registry import RegistryGateway, Transport


class ManifestTests(unittest.TestCase):
    def test_manifest_names_both_yards(self):
        move = Relocation("M-1", "H-7", "Y-1", "Y-2", "2025-06-02")
        sheet = render_manifest(move)
        self.assertIn("Y-1", sheet)
        self.assertIn("Y-2", sheet)
        self.assertIn("not lodged", sheet)

    def test_manifest_shows_the_receipt_once_lodged(self):
        move = Relocation("M-2", "H-8", "Y-1", "Y-2", "2025-06-02", receipt="RCP-REL-M-2")
        self.assertIn("RCP-REL-M-2", render_manifest(move))

    def test_run_has_one_sheet_per_hive(self):
        moves = [
            Relocation("M-3", "H-1", "Y-1", "Y-2", "2025-06-02"),
            Relocation("M-4", "H-2", "Y-1", "Y-2", "2025-06-02"),
        ]
        self.assertEqual(render_run(moves).count("HAULAGE MANIFEST"), 2)


class EnrolmentTests(unittest.TestCase):
    def setUp(self):
        self.transport = Transport()
        self.gateway = RegistryGateway(self.transport)

    def test_enrolling_marks_the_yard(self):
        yard = Yard("Y-5", "Nine Acre", "Bexton")
        reference = enrol_yard(self.gateway, yard)
        self.assertEqual(reference, "RCP-YAR-Y-5")
        self.assertTrue(yard.enrolled)

    def test_season_skips_yards_already_on_the_register(self):
        season = Season(
            2025,
            [
                Yard("Y-6", "Withy Bed", "Bexton", enrolled=True),
                Yard("Y-7", "Cold Harbour", "Bexton"),
            ],
        )
        references = enrol_season(self.gateway, season)
        self.assertEqual(list(references), ["Y-7"])


if __name__ == "__main__":
    unittest.main()
