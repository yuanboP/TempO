import unittest

from clewloft.cloth import Cloth
from clewloft.panel import Panel
from clewloft.suit import Suit


class ClothTests(unittest.TestCase):
    def test_rejects_bad_width(self):
        with self.assertRaises(ValueError):
            Cloth(id="x", width_mm=0, grams_per_m2=100)


class PanelTests(unittest.TestCase):
    def test_rejects_unknown_join(self):
        with self.assertRaises(ValueError):
            Panel("p", 1, 1, 1, joins=frozenset({"head"}))

    def test_chord_lookup(self):
        p = Panel("p", 10, 20, 30)
        self.assertEqual(p.chord("leech"), 20)


class SuitTests(unittest.TestCase):
    def setUp(self):
        self.cloth = Cloth(id="bolt", width_mm=900, grams_per_m2=200)
        self.p1 = Panel("a", 1000, 1100, 800, joins=frozenset({"leech"}))
        self.p2 = Panel("b", 1100, 1200, 700, joins=frozenset({"luff"}))

    def test_add_returns_new_suit(self):
        empty = Suit(self.cloth)
        one = empty.add(self.p1)
        self.assertEqual(len(empty), 0)
        self.assertEqual(len(one), 1)
        self.assertIsNot(one, empty)

    def test_narrow_keeps_allowances_and_joins(self):
        suit = Suit(self.cloth, seam_mm=15, tabling_mm=40).add(self.p1).add(self.p2)
        focused = suit.narrow(1)
        self.assertEqual(len(focused), 1)
        self.assertEqual(focused.panel(0).name, "b")
        self.assertEqual(focused.panel(0).joins, frozenset({"luff"}))
        self.assertEqual(focused.seam_mm, 15)
        self.assertEqual(focused.tabling_mm, 40)
        self.assertEqual(focused.cloth.id, "bolt")

    def test_narrow_out_of_range(self):
        suit = Suit(self.cloth).add(self.p1)
        with self.assertRaises(IndexError):
            suit.narrow(3)

    def test_stamp_changes_when_panel_added(self):
        a = Suit(self.cloth).add(self.p1)
        b = a.add(self.p2)
        self.assertNotEqual(a.stamp(), b.stamp())

    def test_iter_and_panels(self):
        suit = Suit(self.cloth).add(self.p1).add(self.p2)
        self.assertEqual([p.name for p in suit], ["a", "b"])
        self.assertEqual(suit.panels()[0].name, "a")


if __name__ == "__main__":
    unittest.main()
