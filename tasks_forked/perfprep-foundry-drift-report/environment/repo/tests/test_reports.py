import unittest

from meltworks.assay import Heat
from meltworks.recipes import load
from meltworks.reports import (
    docket_line,
    offending_symbols,
    rework_queue,
    shift_summary,
    single_heat_note,
    worst_heats,
)

GOOD = {"Cr": 22.5, "Ni": 5.5, "Mo": 3.2, "N": 0.18, "C": 0.020, "Mn": 1.2}
NEAR = dict(GOOD, Mo=2.4)
BAD = dict(GOOD, Cr=18.0, Mo=1.0, N=0.05)

HEATS = [Heat("H-1", dict(GOOD)), Heat("H-2", dict(NEAR)), Heat("H-3", dict(BAD))]


class ReportsTest(unittest.TestCase):
    def test_shift_summary(self):
        summary = shift_summary(load("duplex-2205"), HEATS)
        self.assertEqual(summary, {"accept": 1, "rework": 1, "reject": 1})

    def test_worst_heats(self):
        self.assertEqual(worst_heats(load("duplex-2205"), HEATS, limit=2), ["H-3", "H-2"])

    def test_rework_queue(self):
        self.assertEqual(rework_queue("duplex-2205", HEATS), ["H-2"])

    def test_offending_symbols(self):
        self.assertEqual(offending_symbols("duplex-2205", HEATS)[0], "Mo")

    def test_docket_line(self):
        self.assertEqual(
            docket_line(load("duplex-2205"), HEATS), "duplex-2205: 1 shipping, 2 held"
        )

    def test_single_heat_note(self):
        self.assertEqual(single_heat_note("duplex-2205", HEATS[0]), "H-1 clears duplex-2205")
        self.assertTrue(single_heat_note("duplex-2205", HEATS[2]).startswith("H-3 reject"))


if __name__ == "__main__":
    unittest.main()
