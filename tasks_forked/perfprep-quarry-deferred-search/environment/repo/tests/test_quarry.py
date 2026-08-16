
import unittest

from quarry import build_index, defer
from quarry.planner import plan, widest_term
from quarry.search import any_match, corpus_size, run

SPEC = {
    "name": "notes",
    "documents": [
        (1, "the quick brown fox"),
        (2, "the lazy dog sleeps"),
        (3, "quick dog, quick fox"),
    ],
}


class TestIndex(unittest.TestCase):
    def test_build(self):
        idx = build_index(SPEC)
        self.assertEqual(idx.lookup("quick"), [1, 3])
        self.assertEqual(idx.lookup("nothing"), [])

    def test_terms(self):
        self.assertIn("dog", build_index(SPEC).terms())


class TestDeferred(unittest.TestCase):
    def test_same_deferred_per_spec(self):
        self.assertIs(defer(SPEC), defer(SPEC))

    def test_get_is_stable(self):
        d = defer(SPEC)
        self.assertIs(d.get(), d.get())

    def test_name(self):
        self.assertEqual(defer(SPEC).name(), "notes")


class TestPlanner(unittest.TestCase):
    def test_plan(self):
        self.assertEqual(plan(SPEC, ["quick", "dog"]), {"quick": [1, 3], "dog": [2, 3]})

    def test_widest(self):
        self.assertEqual(widest_term(SPEC, ["quick", "lazy"]), "quick")


class TestSearch(unittest.TestCase):
    def test_run(self):
        self.assertEqual(run(SPEC, "fox"), [1, 3])

    def test_any_match(self):
        self.assertTrue(any_match(SPEC, "fox"))
        self.assertFalse(any_match(SPEC, "absent"))

    def test_corpus_size(self):
        self.assertEqual(corpus_size(SPEC), 3)


if __name__ == "__main__":
    unittest.main()
