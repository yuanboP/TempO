import unittest

from oast.marks import GrowerMark, read_grower_mark
from oast.pocket import HopPocket


class ReadGrowerMarkTests(unittest.TestCase):
    def test_canonical_stamp(self):
        pocket = HopPocket("p1", "Wye/2024/A17", "fuggle", 9.2, 3)
        self.assertEqual(
            read_grower_mark(pocket),
            GrowerMark("Wye", 2024, "A17"),
        )

    def test_alias_wye_college(self):
        pocket = HopPocket("p2", "Wye College/2023/B4", "golding", 8.1, 1)
        self.assertEqual(read_grower_mark(pocket).house, "Wye")

    def test_alias_fuggle_hall(self):
        pocket = HopPocket("p3", "Fuggle Hall/2022/C9", "challenger", 10.0, 2)
        self.assertEqual(read_grower_mark(pocket), GrowerMark("FuggleHall", 2022, "C9"))

    def test_rejects_malformed(self):
        pocket = HopPocket("p4", "no-slash", "cascade", 7.5, 4)
        with self.assertRaises(ValueError):
            read_grower_mark(pocket)


if __name__ == "__main__":
    unittest.main()
