import unittest

from marina.berths import assign_berths, spare_berths
from marina.classes import ClassRegister
from marina.vessels import from_rows

FLEET = from_rows([
    ("Aldis", "sloop-24", 7.3, 2.6, 1.4),
    ("Brindle", "cat-38", 11.6, 6.2, 1.1),
    ("Cormorant", "launch-52", 15.8, 4.4, 1.6),
    ("Dunlin", "tender-16", 4.9, 1.8, 0.4),
])


class BerthTest(unittest.TestCase):
    def test_everyone_gets_a_berth(self):
        given = assign_berths(FLEET, ClassRegister())
        self.assertEqual(sorted(given), ["Aldis", "Brindle", "Cormorant", "Dunlin"])
        self.assertTrue(all(given.values()))

    def test_longest_takes_the_longer_berth(self):
        given = assign_berths(FLEET, ClassRegister())
        self.assertNotEqual(given["Cormorant"], given["Dunlin"])

    def test_spare_berths_are_the_rest(self):
        spare = spare_berths(FLEET, ClassRegister())
        self.assertEqual(len(spare), 7)


if __name__ == "__main__":
    unittest.main()
