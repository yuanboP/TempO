import unittest

from warpline.draft import broken_diamond, plain_twill
from warpline.metrics import EndsTable, ends_of, measure_ends
from warpline.motif import Band, Pick, Repeat


class MeasureTest(unittest.TestCase):
    def test_pick(self):
        self.assertEqual(measure_ends(Pick("p", 7)), 7)

    def test_band_is_sum(self):
        band = Band("b", [Pick("a", 3), Pick("b", 4)])
        self.assertEqual(measure_ends(band), 7)

    def test_repeat_multiplies(self):
        self.assertEqual(measure_ends(Repeat("r", 5, Pick("a", 3))), 15)

    def test_nested(self):
        self.assertEqual(measure_ends(plain_twill().root), 4 + 3 * 18 + 4)

    def test_ends_of_matches(self):
        root = broken_diamond().root
        self.assertEqual(ends_of(root), measure_ends(root))


class TableTest(unittest.TestCase):
    def test_table_agrees_with_measure(self):
        root = broken_diamond(3).root
        table = EndsTable.build(root)
        from warpline.motif import walk

        for block in walk(root):
            self.assertEqual(table.of(block), measure_ends(block))

    def test_table_covers_every_block(self):
        from warpline.motif import walk

        root = plain_twill().root
        self.assertEqual(len(EndsTable.build(root)), len(list(walk(root))))


if __name__ == "__main__":
    unittest.main()
