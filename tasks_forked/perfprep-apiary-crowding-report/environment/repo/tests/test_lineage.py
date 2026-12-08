import unittest

from apiary.lineage import group_by_line, line_family, lines_overlap, normalise_line


class NormaliseLineTest(unittest.TestCase):
    def test_folds_case_and_separators(self):
        self.assertEqual(normalise_line("  Bruckmoor_Tor "), "bruckmoor-tor")

    def test_blank_labels_have_no_canonical_form(self):
        self.assertIsNone(normalise_line(""))
        self.assertIsNone(normalise_line(None))
        self.assertIsNone(normalise_line("--"))

    def test_overlap_ignores_spelling(self):
        self.assertTrue(lines_overlap("Bruckmoor-Tor", "bruckmoor_tor"))
        self.assertFalse(lines_overlap("bruckmoor-tor", "mellifera-fen"))
        self.assertFalse(lines_overlap(None, None))

    def test_family_is_the_leading_word(self):
        self.assertEqual(line_family("Carnica-Alpina"), "carnica")
        self.assertIsNone(line_family(None))


class GroupByLineTest(unittest.TestCase):
    def test_groups_and_sorts_tags(self):
        groups = group_by_line([("b", "X-1"), ("a", "x_1"), ("c", None)])
        self.assertEqual(groups, {"x-1": ["a", "b"]})


if __name__ == "__main__":
    unittest.main()
