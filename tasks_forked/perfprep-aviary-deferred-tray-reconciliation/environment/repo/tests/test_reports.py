import unittest

from aviary.intake import import_season_log
from aviary.reports import (readable_tally, rejection_digest, session_line,
                            species_tally)

from .helpers import bad_entry, entry, fresh_station


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.station = fresh_station()
        rows = [entry(n, species="PARMAJ") for n in range(1, 4)]
        rows += [entry(n, species="ERIRUB") for n in range(10, 12)]
        rows += [bad_entry(50), bad_entry(51)]
        self.report = import_season_log(self.station, rows)

    def test_species_tally(self):
        tally = species_tally(self.station, self.report.references())
        self.assertEqual(tally, {"PARMAJ": 3, "ERIRUB": 2})

    def test_species_tally_skips_unknown_references(self):
        tally = species_tally(self.station, ["HOLT/98765"])
        self.assertEqual(tally, {})

    def test_readable_tally_is_ordered(self):
        tally = species_tally(self.station, self.report.references())
        self.assertEqual(readable_tally(tally),
                         [("Great Tit", 3), ("Robin", 2)])

    def test_rejection_digest_groups_by_reason(self):
        digest = rejection_digest(self.report)
        self.assertEqual(len(digest), 1)
        reason = next(iter(digest))
        self.assertIn("malformed ring", reason)
        self.assertEqual(len(digest[reason]), 2)

    def test_session_line(self):
        line = session_line(self.station, self.report)
        self.assertEqual(line, "HOLT: 5 lodged, 2 rejected (warden e.pye)")


if __name__ == "__main__":
    unittest.main()
