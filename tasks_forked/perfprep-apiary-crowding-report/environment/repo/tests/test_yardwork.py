import unittest

from apiary.grafting import families_present, graft_candidates
from apiary.inspection import hive_card, inspection_sheet, unregistered_tags
from apiary.registry import RegistryClient
from apiary.rotation import rotation_plan, season_summary
from tests.fixtures import small_yard


class InspectionTest(unittest.TestCase):
    def test_sheet_keeps_standing_order(self):
        rows = inspection_sheet(small_yard(), RegistryClient())
        self.assertEqual([row["tag"] for row in rows], small_yard().tags())
        self.assertEqual(rows[0]["line"], "bruckmoor-tor")

    def test_unknown_queen_leaves_the_line_blank(self):
        rows = inspection_sheet(small_yard(), RegistryClient())
        self.assertIsNone(rows[4]["line"])

    def test_hive_card_names_the_breeder(self):
        yard = small_yard()
        card = hive_card(yard.hive("HB-01"), RegistryClient())
        self.assertEqual(card["queen"], "QR-0001")
        self.assertEqual(card["line"], "bruckmoor-tor")
        self.assertTrue(card["breeder"])

    def test_unregistered_tags(self):
        self.assertEqual(unregistered_tags(small_yard(), RegistryClient()), ["HB-05"])


class RotationTest(unittest.TestCase):
    def test_plan_is_oldest_first(self):
        plan = rotation_plan(small_yard(), RegistryClient(), 2026)
        ages = [row["age"] for row in plan]
        self.assertEqual(ages, sorted(ages, reverse=True))
        self.assertTrue(all(row["age"] >= 3 for row in plan))

    def test_summary_counts_the_yard(self):
        summary = season_summary(small_yard(), RegistryClient(), 2026)
        self.assertEqual(summary["hives"], 6)
        self.assertEqual(summary["yard"], "Hollow Beck")


class GraftingTest(unittest.TestCase):
    def test_candidates_need_brood(self):
        rows = graft_candidates(small_yard(), RegistryClient())
        self.assertEqual([row["tag"] for row in rows], ["HB-04", "HB-01", "HB-02", "HB-06"])

    def test_family_filter(self):
        rows = graft_candidates(small_yard(), RegistryClient(), family="bruckmoor")
        self.assertEqual([row["tag"] for row in rows], ["HB-04", "HB-01", "HB-02"])

    def test_families_present(self):
        self.assertEqual(families_present(small_yard(), RegistryClient()),
                         ["bruckmoor", "ligustica", "mellifera"])


if __name__ == "__main__":
    unittest.main()
