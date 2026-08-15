"""Sidebar rendering tests."""

import unittest

from inkwell import NoteStore, rail_lines


class SidebarTest(unittest.TestCase):
    def setUp(self):
        self.store = NoteStore()
        self.store.add("tea", tags=["recipe"])
        self.store.add("soup", tags=["recipe", "winter"])
        self.store.add("skis", tags=["winter", "travel"])
        self.store.add("scarf", tags=["winter"])

    def test_lines_are_busiest_first(self):
        self.assertEqual(rail_lines(self.store),
                         ["winter (3)", "recipe (2)", "travel (1)"])

    def test_limit_truncates(self):
        self.assertEqual(rail_lines(self.store, limit=1), ["winter (3)"])


if __name__ == "__main__":
    unittest.main()
