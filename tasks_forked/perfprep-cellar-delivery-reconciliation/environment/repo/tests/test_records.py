import unittest

from cellar.records import Bottle, format_name, parse_row


class RecordTests(unittest.TestCase):
    def test_parse_short_row(self):
        bottle = parse_row("Ardenne | Clos du Vent | 2016 | bottle")
        self.assertEqual(bottle, Bottle("Ardenne", "Clos du Vent", 2016, 750))
        self.assertEqual(bottle.position, "")

    def test_parse_racked_row(self):
        bottle = parse_row("Belmont | Cuvee Rouge | 2018 | magnum | C1 | 2")
        self.assertEqual(bottle.format_ml, 1500)
        self.assertEqual(bottle.position, "C1-02")

    def test_numeric_format(self):
        self.assertEqual(parse_row("X | Y | 2001 | 500").format_ml, 500)

    def test_short_row_rejected(self):
        with self.assertRaises(ValueError):
            parse_row("Ardenne | Clos du Vent | 2016")

    def test_format_name(self):
        self.assertEqual(format_name(1500), "magnum")
        self.assertEqual(format_name(500), "500ml")


if __name__ == "__main__":
    unittest.main()
