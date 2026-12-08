import unittest

from vaultworks import catalog
from vaultworks.drafting import (
    describe_folio,
    draft_condition_report,
    draft_seat_list,
    draft_transfer_note,
)


class DraftingTests(unittest.TestCase):
    def test_describe_folio_shape(self):
        entry = describe_folio("NA-002")
        self.assertEqual(
            sorted(entry), ["condition", "leaves", "ref", "shelf", "title"]
        )
        self.assertEqual(entry["ref"], "NA-002")

    def test_condition_report_flags_only_unsound_folios(self):
        box = catalog.box("T-14")
        report = draft_condition_report(box)
        self.assertEqual(report["box"], "T-14")
        for row in report["flagged"]:
            self.assertNotEqual(row["condition"], "sound")
        flagged = {row["ref"] for row in report["flagged"]}
        expected = {
            ref for ref in box.refs if catalog.folio(ref).condition != "sound"
        }
        self.assertEqual(flagged, expected)

    def test_transfer_note_totals(self):
        box = catalog.box("R-03")
        note = draft_transfer_note(box)
        self.assertEqual(note["folios"], len(box.refs))
        self.assertEqual(
            note["leaves"], sum(catalog.folio(ref).leaves for ref in box.refs)
        )
        self.assertEqual(note["shelves"], ("south-c", "north-a"))

    def test_seat_list_is_ordered_by_shelf(self):
        seats = draft_seat_list(catalog.box("R-03"))
        self.assertEqual(list(seats), sorted(seats))
        self.assertEqual(len(seats), 6)


if __name__ == "__main__":
    unittest.main()
