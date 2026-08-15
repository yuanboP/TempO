import unittest

from quarry.profile import build_profiles
from quarry.store import TableStore


class ProfileTest(unittest.TestCase):
    def test_variety(self):
        store = TableStore()
        table = store.load("pets", ["pet_id", "species"],
                           [(1, "cat"), (2, "dog"), (3, "cat")])
        self.assertEqual([p.variety for p in table.profile], [3, 2])

    def test_kinds(self):
        profiles = build_profiles(["a", "b", "c", "d"],
                                  [(1, 1.5, "x", None), (2, 2, "y", None)])
        self.assertEqual([p.kind for p in profiles], ["int", "number", "text", "empty"])

    def test_mixed_kind(self):
        profiles = build_profiles(["a"], [(1,), ("one",)])
        self.assertEqual(profiles[0].kind, "mixed")


if __name__ == "__main__":
    unittest.main()
