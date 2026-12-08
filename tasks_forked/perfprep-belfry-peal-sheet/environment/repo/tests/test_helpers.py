import unittest

from belfry.helpers import consult_bell, consult_note, load_bells
from belfry.sample import opened_tower


class HelperTests(unittest.TestCase):
    def setUp(self):
        self.tower = opened_tower()

    def test_consult_bell_known(self):
        bell = consult_bell(self.tower, "Swithun")
        self.assertEqual(bell.cwt, 21)
        self.assertEqual(bell.ring, "back")

    def test_consult_bell_missing(self):
        self.assertIsNone(consult_bell(self.tower, "GreatTom"))

    def test_load_bells_preserves_order_and_gaps(self):
        loaded = load_bells(self.tower, ["Gabriel", "Nope", "Wulstan"])
        self.assertEqual(loaded[0].mark, "Gabriel")
        self.assertIsNone(loaded[1])
        self.assertEqual(loaded[2].mark, "Wulstan")

    def test_consult_note(self):
        self.assertEqual(consult_note(self.tower, "Hilda"), "C#5")
        self.assertIsNone(consult_note(self.tower, "Nope"))


if __name__ == "__main__":
    unittest.main()
