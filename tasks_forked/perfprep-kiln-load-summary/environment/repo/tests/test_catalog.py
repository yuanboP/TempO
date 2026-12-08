import unittest

from kilnhouse import catalog
from kilnhouse.studio import Studio
from tests.support import drop_studio_folder, make_studio_folder


class ProfileBookTest(unittest.TestCase):
    def setUp(self):
        self.root = make_studio_folder()
        self.addCleanup(drop_studio_folder, self.root)

    def test_reads_every_glaze(self):
        book = catalog.read_profile_book(self.root)
        self.assertEqual(len(book), 6)
        self.assertEqual(book.revision, "2024-a")

    def test_alias_points_at_the_same_profile(self):
        book = catalog.read_profile_book(self.root)
        self.assertEqual(book.get("house-white"), book.get("matte-white"))

    def test_unknown_code(self):
        book = catalog.read_profile_book(self.root)
        self.assertIsNone(book.get("nope"))
        with self.assertRaises(catalog.UnknownGlaze):
            book.profile_for("nope")

    def test_rejects_negative_hold(self):
        bad = [{"code": "x", "peak_cone": 6, "hold_minutes": -1}]
        root = make_studio_folder(glazes=bad)
        self.addCleanup(drop_studio_folder, root)
        with self.assertRaises(ValueError):
            catalog.read_profile_book(root)

    def test_studio_lists_kilns(self):
        self.assertEqual(Studio(self.root).kiln_names(), ["bailey", "skutt"])


if __name__ == "__main__":
    unittest.main()
