"""Store behaviour tests."""

import unittest

from inkwell import NoteStore


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.store = NoteStore()

    def test_add_assigns_increasing_ids(self):
        first = self.store.add("first")
        second = self.store.add("second")
        self.assertLess(first.id, second.id)

    def test_get_returns_the_note(self):
        made = self.store.add("groceries", tags=["home"])
        self.assertEqual(self.store.get(made.id).title, "groceries")

    def test_get_unknown_id_raises(self):
        with self.assertRaises(KeyError):
            self.store.get(99)

    def test_remove_forgets_the_note(self):
        made = self.store.add("scratch")
        self.store.remove(made.id)
        self.assertEqual(len(self.store), 0)
        with self.assertRaises(KeyError):
            self.store.get(made.id)

    def test_all_is_oldest_first(self):
        titles = ["one", "two", "three"]
        for title in titles:
            self.store.add(title)
        self.assertEqual([n.title for n in self.store.all()], titles)

    def test_matching_filters_by_tag(self):
        tea = self.store.add("tea", tags=["recipe"])
        self.store.add("bike ride", tags=["exercise"])
        soup = self.store.add("soup", tags=["recipe", "winter"])
        self.assertEqual(self.store.matching("recipe"), [tea, soup])

    def test_matching_unknown_tag_is_empty(self):
        self.store.add("tea", tags=["recipe"])
        self.assertEqual(self.store.matching("travel"), [])

    def test_retag_replaces_tags(self):
        tea = self.store.add("tea", tags=["recipe"])
        self.store.retag(tea.id, ["draft"])
        self.assertEqual(self.store.matching("recipe"), [])
        self.assertEqual(self.store.matching("draft"), [tea])

    def test_rail_counts_tags(self):
        self.store.add("tea", tags=["recipe"])
        self.store.add("soup", tags=["recipe", "winter"])
        self.store.add("skis", tags=["winter"])
        self.store.add("scarf", tags=["winter"])
        self.assertEqual(self.store.rail(), [("winter", 3), ("recipe", 2)])

    def test_rail_drops_empty_tags(self):
        tea = self.store.add("tea", tags=["recipe"])
        self.store.remove(tea.id)
        self.assertEqual(self.store.rail(), [])


if __name__ == "__main__":
    unittest.main()
