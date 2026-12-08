
import unittest

from postbag import Item, NoSuchLabel, Postbag, fold
from postbag.delivery import destinations, round_sheet, weight_under
from postbag.tally import arrived_before, count_under, first_labelled


def bag():
    return Postbag([Item("Air Mail", 100, "Ayr"),
                    Item("surface", 250, "Bath"),
                    Item("  AIR   mail ", 80, "Crewe"),
                    Item("Parcel", 900, "Deal")])


class TestBag(unittest.TestCase):
    def test_fold(self):
        self.assertEqual(fold("  AIR   mail "), "air mail")

    def test_under_ignores_case_and_spacing(self):
        self.assertEqual(len(bag().under("air MAIL")), 2)

    def test_no_such_label(self):
        with self.assertRaises(NoSuchLabel):
            bag().under("nope")

    def test_labels_and_len(self):
        self.assertEqual(sorted(bag().labels()), ["air mail", "parcel", "surface"])
        self.assertEqual(len(bag()), 4)


class TestDelivery(unittest.TestCase):
    def test_destinations(self):
        self.assertEqual(destinations(bag(), "AIR MAIL"), ["Ayr", "Crewe"])

    def test_weight_under(self):
        self.assertEqual(weight_under(bag(), "air mail"), 180)

    def test_round_sheet(self):
        self.assertEqual(round_sheet(bag(), ["surface", "nope"]), {"surface": 250})


class TestTally(unittest.TestCase):
    def test_first_labelled(self):
        self.assertEqual(first_labelled(bag(), "AIR mail").destination, "Ayr")

    def test_first_labelled_unknown(self):
        with self.assertRaises(NoSuchLabel):
            first_labelled(bag(), "nope")

    def test_arrived_before(self):
        self.assertEqual(len(arrived_before(bag(), "parcel")), 3)

    def test_arrived_before_unknown(self):
        with self.assertRaises(NoSuchLabel):
            arrived_before(bag(), "nope")

    def test_count_under(self):
        self.assertEqual(count_under(bag(), "  air mail  "), 2)


if __name__ == "__main__":
    unittest.main()
