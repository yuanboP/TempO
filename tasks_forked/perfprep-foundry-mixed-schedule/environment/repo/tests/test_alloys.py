import unittest

from foundry import alloys


class AlloyBookTests(unittest.TestCase):
    def test_lookup_is_case_insensitive(self):
        self.assertIs(alloys.lookup("gx40"), alloys.lookup("GX40"))
        self.assertEqual(alloys.lookup("  cf8m ").grade, "CF8M")

    def test_unknown_grade(self):
        with self.assertRaises(alloys.UnknownGrade):
            alloys.lookup("ZZ99")

    def test_grades_listed(self):
        self.assertEqual(alloys.grades(), ["B148", "CF8M", "GX40", "LM25"])

    def test_light_alloy(self):
        self.assertTrue(alloys.is_light_alloy(alloys.lookup("LM25")))
        self.assertFalse(alloys.is_light_alloy(alloys.lookup("GX40")))


if __name__ == "__main__":
    unittest.main()
