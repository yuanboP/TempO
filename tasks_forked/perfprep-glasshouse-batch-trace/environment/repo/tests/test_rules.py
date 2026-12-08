import unittest

from glasshouse.rules import DuplicateRule, Rule, RuleBook, matches
from glasshouse.presets import house_book


class MatchesTests(unittest.TestCase):
    def test_matches_normalises_first(self):
        self.assertTrue(matches("bay.* warm", [" BAY.4 ", "Warm"]))

    def test_matches_negation(self):
        self.assertFalse(matches("bay.* !vented", ["bay.4", "VENTED"]))


class RuleBookTests(unittest.TestCase):
    def test_registration_order_is_kept(self):
        book = house_book()
        self.assertEqual(
            [rule.id for rule in book.rules][:3],
            ["vent-warm", "mist-dry", "shade-bright"],
        )

    def test_matcher_is_available_per_rule(self):
        book = house_book()
        self.assertEqual(book.matcher_for("mist-dry").source, "bay.* dry")

    def test_duplicate_ids_rejected(self):
        book = RuleBook()
        book.add(Rule("a", "bay.*", "vents", "open"))
        with self.assertRaises(DuplicateRule):
            book.add(Rule("a", "bay.1", "vents", "open"))

    def test_zones(self):
        book = RuleBook(
            [
                Rule("a", "bay.*", "vents", "open"),
                Rule("b", "bay.1", "vents", "shut"),
                Rule("c", "bay.2", "fans", "spin"),
            ]
        )
        self.assertEqual(book.zones(), ["vents", "fans"])

    def test_len_and_iter(self):
        book = house_book()
        self.assertEqual(len(book), len(list(book)))


if __name__ == "__main__":
    unittest.main()
