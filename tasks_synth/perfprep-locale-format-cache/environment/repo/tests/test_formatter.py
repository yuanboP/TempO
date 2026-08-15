
import unittest

from fmtlocale import format_value, UnknownKind
from fmtlocale.formatter import Formatter
from fmtlocale.report import share_line, size_line, total_line
from fmtlocale.rows import format_column, format_pairs


class TestFormatValue(unittest.TestCase):
    def test_number(self):
        self.assertEqual(format_value("en", "number", 1234.5), "1,234.50")
        self.assertEqual(format_value("de", "number", 1234.5), "1.234,50")

    def test_currency_side(self):
        self.assertEqual(format_value("en", "currency", 5), "$5.00")
        self.assertEqual(format_value("de", "currency", 5), "5,00 EUR")

    def test_percent(self):
        self.assertEqual(format_value("en", "percent", 0.125), "12.50%")

    def test_unknown_kind(self):
        with self.assertRaises(UnknownKind):
            format_value("en", "hologram", 1)


class TestFormatter(unittest.TestCase):
    def test_apply(self):
        formatter = Formatter("de")
        self.assertEqual(formatter.apply("number", 1000), "1.000,00")
        self.assertEqual(formatter.kinds(), ["number"])


class TestRows(unittest.TestCase):
    def test_column(self):
        self.assertEqual(format_column("en", "number", [1, 2]), ["1.00", "2.00"])

    def test_pairs(self):
        self.assertEqual(format_pairs("en", [("number", 1), ("percent", 0.5)]),
                         ["1.00", "50.00%"])


class TestReport(unittest.TestCase):
    def test_lines(self):
        self.assertEqual(total_line("en", 3), "total: $3.00")
        self.assertTrue(share_line("en", 0.5).endswith("%"))
        self.assertTrue(size_line("en", 2048).endswith("kB"))


if __name__ == "__main__":
    unittest.main()
