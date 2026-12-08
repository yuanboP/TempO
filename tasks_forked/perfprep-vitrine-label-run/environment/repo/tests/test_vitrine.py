
import unittest

from vitrine import Piece, Store, UnknownMaker
from vitrine.labels import label_for, label_text, maker_name
from vitrine.listing import listing, makers_represented


def store():
    return Store({"m1": {"name": "Anni Albers"}, "m2": {"name": "Lucie Rie"}})


def pieces():
    return [Piece("a.1", "Wall Hanging", "m1", 1926),
            Piece("a.2", "Bowl", "m2"),
            Piece("a.3", "Fragment", "gone")]


class TestStore(unittest.TestCase):
    def test_maker(self):
        self.assertEqual(store().maker("m1")["name"], "Anni Albers")

    def test_unknown(self):
        with self.assertRaises(UnknownMaker):
            store().maker("nope")

    def test_makers_collapses_repeats(self):
        got = store().makers(["m1", "m2", "m1"])
        self.assertEqual(sorted(got), ["m1", "m2"])


class TestListing(unittest.TestCase):
    def test_listing(self):
        rows = listing(store(), pieces())
        self.assertEqual(rows[0][2], "Anni Albers")
        self.assertEqual(rows[2][2], "unattributed")

    def test_makers_represented(self):
        self.assertEqual(makers_represented(store(), pieces()),
                         ["Anni Albers", "Lucie Rie"])


class TestLabels(unittest.TestCase):
    def test_maker_name(self):
        self.assertEqual(maker_name(store(), pieces()[0]), "Anni Albers")

    def test_maker_name_missing(self):
        self.assertEqual(maker_name(store(), pieces()[2]), "unattributed")

    def test_label_text(self):
        self.assertEqual(label_text("Bowl", "Lucie Rie", None), "Bowl -- Lucie Rie")

    def test_label_for(self):
        self.assertEqual(label_for(store(), pieces()[0]),
                         "Wall Hanging -- Anni Albers, 1926")


if __name__ == "__main__":
    unittest.main()
