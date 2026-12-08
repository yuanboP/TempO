import unittest

from tallyroom.codebook import Codebook
from tallyroom.table import ResponseTable


def wave():
    return ResponseTable(
        Codebook({"yeah": "yes", "nope": "no"}),
        {
            "attended": ["Yes", "no", "YES ", "Yeah", "Nope", "yes"],
            "region": ["North", "north", "South", "South", "North", "SOUTH"],
        },
    )


class TableTest(unittest.TestCase):
    def test_length_and_names(self):
        table = wave()
        self.assertEqual(len(table), 6)
        self.assertEqual(sorted(table.column_names), ["attended", "region"])

    def test_factorize_codes_and_levels(self):
        codes, levels = wave().factorize("attended")
        self.assertEqual(levels, ["yes", "no"])
        self.assertEqual(codes, [0, 1, 0, 0, 1, 0])

    def test_factorize_is_stable(self):
        table = wave()
        self.assertIs(table.factorize("region"), table.factorize("region"))

    def test_replacing_a_column_reencodes(self):
        table = wave()
        table.factorize("attended")
        table.add_column("attended", ["no", "no", "no", "no", "no", "no"])
        codes, levels = table.factorize("attended")
        self.assertEqual(levels, ["no"])
        self.assertEqual(codes, [0] * 6)

    def test_ragged_column_rejected(self):
        table = wave()
        with self.assertRaises(ValueError):
            table.add_column("mood", ["ok"])

    def test_missing_column(self):
        with self.assertRaises(KeyError):
            wave().column("nope")

    def test_select(self):
        narrowed = wave().select(["region"])
        self.assertEqual(narrowed.column_names, ["region"])
        self.assertEqual(len(narrowed), 6)


if __name__ == "__main__":
    unittest.main()
