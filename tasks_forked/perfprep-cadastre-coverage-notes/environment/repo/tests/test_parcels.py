import contextlib
import io
import unittest

from cadastre import cli, parcels


class Parsing(unittest.TestCase):
    def test_parse(self):
        parcel = parcels.parse_parcel("R4-118-07-N | Ilse Vandermeer | 640")
        self.assertEqual(parcel.code, "R4-118-07-N")
        self.assertEqual(parcel.owner, "Ilse Vandermeer")
        self.assertEqual(parcel.area_m2, 640)
        self.assertEqual(parcel.sector, "R4")

    def test_bad_field_count(self):
        with self.assertRaises(parcels.RollError):
            parcels.parse_parcel("R4-118-07-N | Ilse")

    def test_bad_area(self):
        with self.assertRaises(parcels.RollError):
            parcels.parse_parcel("R4-118-07-N | Ilse | lots")

    def test_load_roll_skips_comments(self):
        text = "# header\n\nR4-118-07-N | A | 1\nR4-118-08-S | B | 2\n"
        self.assertEqual(len(parcels.load_roll(text)), 2)

    def test_sectors(self):
        roll = parcels.load_roll("R4-1-1-N | A | 1\nR7-1-1-N | B | 2\nR4-2-1-N | C | 3")
        self.assertEqual(parcels.sectors(roll), ["R4", "R7"])


class Counter(unittest.TestCase):
    def test_check_one(self):
        self.assertEqual(cli.check_one("R4-*-*-N", "R4-118-07-N"), "R4-118-07-N: covered")

    def test_check_line(self):
        out = cli.check_line("R4-*-*-N", "R4-118-07-S | A | 1")
        self.assertEqual(out, "R4-118-07-S: suffix segment 'S' does not satisfy 'N'")

    def test_main_usage(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.main([]), 2)
        self.assertIn("usage", out.getvalue())

    def test_main_ok(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(cli.main(["R4-*-*-N", "R4-118-07-N"]), 0)
        self.assertEqual(out.getvalue().strip(), "R4-118-07-N: covered")


if __name__ == "__main__":
    unittest.main()
