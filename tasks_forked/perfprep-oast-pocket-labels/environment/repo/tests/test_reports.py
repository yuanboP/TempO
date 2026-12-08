import unittest

from oast.models import Lot
from oast.reports import daily_slate


class ReportTests(unittest.TestCase):
    def test_slate_counts_known_lots(self):
        lots = [
            Lot("1", "FUG", 80.0, garden="Wye"),
            Lot("2", "CSC", 90.0, garden="Wye"),
            Lot("3", "NOPE", 10.0, garden="Ghost"),
            Lot("4", "HAL", 70.0, garden="Hallertau"),
        ]
        slate = daily_slate(lots)
        self.assertEqual(slate.lot_count, 3)
        self.assertEqual(slate.variety_names, ("Fuggle", "Cascade", "Hallertau"))
        self.assertEqual(slate.floors_in_use, ("lower", "upper"))
        self.assertEqual(slate.gardens, ("Wye", "Hallertau"))

    def test_empty_slate(self):
        slate = daily_slate([])
        self.assertEqual(slate.lot_count, 0)
        self.assertEqual(slate.variety_names, ())
        self.assertEqual(slate.floors_in_use, ())


if __name__ == "__main__":
    unittest.main()
