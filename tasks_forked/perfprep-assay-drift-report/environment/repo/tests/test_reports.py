import unittest

from assay.bank import InstrumentBank
from assay.reports import intensity_table, saturation_flags, window_totals
from assay.specimens import batch_from_rows

ROWS = [
    ("sp-1", "uv", 0.42, 0.40),
    ("sp-2", "vis", 1.90, 1.90),
    ("sp-3", "nir", 0.05, 0.05),
    ("sp-4", "swir", 1.20, 1.25),
]


def sample_batch():
    return batch_from_rows("b-1", ROWS)


class ReportTest(unittest.TestCase):
    def test_intensity_table_shape(self):
        rows = intensity_table(sample_batch(), bank=InstrumentBank())
        self.assertEqual([r["ident"] for r in rows], ["sp-1", "sp-2", "sp-3", "sp-4"])
        self.assertEqual(rows[0]["window"], "UV 280 nm")
        self.assertAlmostEqual(rows[0]["absorbance"], 0.42, places=2)

    def test_saturation_flags(self):
        rows = saturation_flags(sample_batch(), ceiling=1.5, bank=InstrumentBank())
        self.assertEqual([r["saturated"] for r in rows], [False, True, False, False])

    def test_window_totals(self):
        totals = window_totals(sample_batch(), bank=InstrumentBank())
        self.assertEqual(set(totals), {"UV 280 nm", "Visible 450 nm", "Near IR 730 nm", "Short-wave IR 1450 nm"})

    def test_reports_share_one_channel(self):
        bank = InstrumentBank()
        intensity_table(sample_batch(), bank=bank)
        self.assertEqual(bank.opened, 1)


if __name__ == "__main__":
    unittest.main()
