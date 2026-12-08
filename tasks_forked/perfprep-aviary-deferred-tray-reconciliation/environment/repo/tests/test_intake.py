import unittest

from aviary.intake import (Outcome, adopt_ringing_course, import_season_log,
                           merge_recovery_file, sift)

from .helpers import bad_entry, entry, fresh_station


class SiftTests(unittest.TestCase):
    def test_splits_good_from_bad(self):
        accepted, rejected = sift([entry(1), bad_entry(2), entry(3)])
        self.assertEqual(len(accepted), 2)
        self.assertEqual(len(rejected), 1)
        self.assertEqual(rejected[0][0], "not-a-ring")

    def test_non_dict_rows_are_rejected(self):
        accepted, rejected = sift(["a stray line"])
        self.assertEqual(accepted, [])
        self.assertEqual(rejected[0][0], None)


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.station = fresh_station()

    def test_season_log(self):
        rows = [entry(n) for n in range(1, 6)] + [bad_entry(99)]
        report = import_season_log(self.station, rows)
        self.assertEqual(len(report.receipts), 5)
        self.assertEqual(len(report.rejected), 1)
        self.assertEqual(report.total, 6)
        self.assertEqual(len(report.references()), 5)

    def test_recovery_file_stamps_site(self):
        rows = []
        for n in range(1, 4):
            row = entry(n)
            del row["site"]
            rows.append(row)
        report = merge_recovery_file(self.station, rows, "SPURN")
        stored = self.station.retrieve(report.references()[0])
        self.assertEqual(stored["site"], "SPURN")

    def test_recovery_file_keeps_a_site_it_was_given(self):
        report = merge_recovery_file(self.station, [entry(1, site="GIBPT")],
                                     "SPURN")
        stored = self.station.retrieve(report.references()[0])
        self.assertEqual(stored["site"], "GIBPT")

    def test_course_credits_the_trainer(self):
        rows = [entry(n, handler="trainee") for n in range(1, 5)]
        report = adopt_ringing_course(self.station, rows, "d.okill")
        for reference in report.references():
            self.assertEqual(self.station.retrieve(reference)["handler"],
                             "d.okill")

    def test_source_rows_are_not_mutated(self):
        row = entry(1, handler="trainee")
        adopt_ringing_course(self.station, [row], "d.okill")
        self.assertEqual(row["handler"], "trainee")


class OutcomeTests(unittest.TestCase):
    def test_equality_and_repr(self):
        one = Outcome("GB-4400001", "lodged", "HOLT/00001")
        two = Outcome("GB-4400001", "lodged", "HOLT/00001")
        self.assertEqual(one, two)
        self.assertEqual(len({one, two}), 1)
        self.assertIn("GB-4400001", repr(one))

    def test_unequal_to_other_types(self):
        self.assertNotEqual(Outcome("a", "b", "c"), ("a", "b", "c"))


if __name__ == "__main__":
    unittest.main()
