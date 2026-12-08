import unittest

from letterpress.case import TypeCase
from letterpress.copyfit import wrap_copy


class WrapCopyTests(unittest.TestCase):
    def setUp(self):
        self.case = TypeCase()

    def test_empty_copy_yields_no_lines(self):
        self.assertEqual(wrap_copy("", 120, self.case, "roman"), [])
        self.assertEqual(wrap_copy("   ", 120, self.case, "roman"), [])

    def test_short_copy_stays_on_one_line(self):
        text = "thin space"
        lines = wrap_copy(text, 240, self.case, "roman")
        self.assertEqual(lines, ["thin space"])

    def test_tight_measure_breaks_on_words(self):
        text = "copper thin space quad"
        lines = wrap_copy(text, 40, self.case, "roman")
        self.assertEqual(lines, ["copper", "thin", "space", "quad"])

    def test_unbreakable_word_stays_intact(self):
        lines = wrap_copy("copper", 20, self.case, "roman")
        self.assertEqual(lines, ["copper"])

    def test_style_changes_measured_width(self):
        text = "Quoins lock the forme"
        roman = wrap_copy(text, 90, self.case, "roman")
        display = wrap_copy(text, 90, self.case, "display")
        self.assertGreaterEqual(len(display), len(roman))
