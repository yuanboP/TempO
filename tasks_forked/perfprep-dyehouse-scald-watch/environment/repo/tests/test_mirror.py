import unittest

from dyehouse.mirror import RecipeMirror
from dyehouse.shed import open_shed

from tests.fixtures import CARDS, RECIPES


class MirrorTest(unittest.TestCase):
    def test_open_shed_leaves_mirror_ready(self):
        shed = open_shed(RECIPES, CARDS)
        self.assertEqual(shed.mirror.refreshes, 1)
        self.assertEqual(shed.mirror.shades(), ["VT-10", "VT-20", "VT-30", "VT-40"])

    def test_view_is_stable_between_refreshes(self):
        shed = open_shed(RECIPES, CARDS)
        before = shed.archive.exchanges
        shed.mirror.view()
        shed.mirror.view()
        self.assertEqual(shed.archive.exchanges, before)

    def test_contains(self):
        shed = open_shed(RECIPES, CARDS)
        self.assertIn("VT-30", shed.mirror)
        self.assertNotIn("ZZ-99", shed.mirror)

    def test_lazy_first_view(self):
        shed = open_shed(RECIPES, CARDS)
        mirror = RecipeMirror(shed.archive)
        self.assertEqual(mirror.refreshes, 0)
        mirror.view()
        self.assertEqual(mirror.refreshes, 1)


if __name__ == "__main__":
    unittest.main()
