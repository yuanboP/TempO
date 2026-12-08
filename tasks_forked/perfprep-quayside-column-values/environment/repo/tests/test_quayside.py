
import unittest

from quayside import Column, Sheet, UnknownColumn
from quayside.columns import column_at, columns_left_of, width_of
from quayside.render import render, required_missing, value


def sheet():
    return Sheet([Column("ref", "text", 8, required=True),
                  Column("tonnes", "number", 10),
                  Column("bonded", "flag", 6)])


def row():
    return {"ref": "A-1", "tonnes": "12.5", "bonded": "yes"}


class TestSheet(unittest.TestCase):
    def test_column(self):
        self.assertEqual(sheet().column("tonnes").kind, "number")

    def test_unknown(self):
        with self.assertRaises(UnknownColumn):
            sheet().column("nope")

    def test_first_declaration_wins(self):
        s = Sheet([Column("a", "text", 1), Column("a", "number", 9)])
        self.assertEqual(s.column("a").width, 1)

    def test_headings_and_len(self):
        self.assertEqual(sheet().headings(), ["ref", "tonnes", "bonded"])
        self.assertEqual(len(sheet()), 3)


class TestRender(unittest.TestCase):
    def test_value_casts(self):
        self.assertEqual(value(sheet(), row(), "tonnes"), 12.5)
        self.assertTrue(value(sheet(), row(), "bonded"))

    def test_value_of_absent_cell(self):
        self.assertIsNone(value(sheet(), {}, "tonnes"))

    def test_render_skips_undeclared(self):
        self.assertEqual(render(sheet(), row(), ["ref", "nope"]), {"ref": "A-1"})

    def test_required_missing(self):
        self.assertEqual(required_missing(sheet(), {}), ["ref"])


class TestColumns(unittest.TestCase):
    def test_column_at(self):
        self.assertEqual(column_at(sheet(), "bonded").width, 6)

    def test_column_at_unknown(self):
        with self.assertRaises(UnknownColumn):
            column_at(sheet(), "nope")

    def test_columns_left_of(self):
        self.assertEqual([c.heading for c in columns_left_of(sheet(), "bonded")],
                         ["ref", "tonnes"])

    def test_columns_left_of_unknown(self):
        with self.assertRaises(UnknownColumn):
            columns_left_of(sheet(), "nope")

    def test_width_of(self):
        self.assertEqual(width_of(sheet(), "ref"), 8)


if __name__ == "__main__":
    unittest.main()
