import unittest

from ropewalk.catalog import parse_catalog


class CatalogTests(unittest.TestCase):
    def test_skips_blanks_and_comments(self):
        rows = parse_catalog(
            """
            # header
            hawser|S:3/Z:2/S:3

            shroud|S:4/Z:4
            """
        )
        self.assertEqual(
            rows,
            [("hawser", "S:3/Z:2/S:3"), ("shroud", "S:4/Z:4")],
        )

    def test_bad_line(self):
        with self.assertRaises(ValueError):
            parse_catalog("no-pipe-here")
        with self.assertRaises(ValueError):
            parse_catalog("|S:3")


if __name__ == "__main__":
    unittest.main()
