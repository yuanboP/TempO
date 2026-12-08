import unittest

from herbarium.errors import CellRejected, SheetConflict, UnknownCaption
from herbarium.templates import house_template
from herbarium.transcribe import (
    blank_record,
    plan_transcription,
    sheet_completeness,
    transcribe_sheet,
)
from herbarium.values import coerce_cell, is_blank, render_cell

SHEET = [
    ("Accession No.", "10,431"),
    ("Determination", "Carex flacca  Schreb."),
    ("Legit", "M. Ashby"),
    ("Coll. no", "#218"),
    ("Date", "1974/06/11"),
    ("Locality", "Dunes north of Formby"),
    ("Elevation", "6"),
    ("Remarks", "on damp slack; frequent"),
]


class TranscribeSheetTests(unittest.TestCase):
    def test_reads_every_box(self):
        record = transcribe_sheet(house_template(), SHEET)
        self.assertEqual(record["accession"], 10431)
        self.assertEqual(record["taxon"], "Carex flacca Schreb.")
        self.assertEqual(record["collector"], "M. Ashby")
        self.assertEqual(record["collector_number"], 218)
        self.assertEqual(record["gathered_on"], "1974-06-11")
        self.assertEqual(record["altitude"], 6)
        self.assertEqual(record["notes"], ("on damp slack", "frequent"))

    def test_untouched_slots_stay_empty(self):
        record = transcribe_sheet(house_template(), SHEET)
        self.assertIsNone(record["family"])
        self.assertEqual(record["determiners"], ())

    def test_blank_record_covers_the_schema(self):
        schema = house_template()
        self.assertEqual(set(blank_record(schema)), set(schema.keys))

    def test_repeated_slot_is_a_conflict(self):
        entries = SHEET + [("Family", "Cyperaceae"), ("Nat. Ord.", "Cyperaceae")]
        with self.assertRaises(SheetConflict):
            transcribe_sheet(house_template(), entries)

    def test_repeatable_slots_accumulate(self):
        entries = SHEET + [("Observations", "leaves glaucous")]
        record = transcribe_sheet(house_template(), entries)
        self.assertEqual(
            record["notes"], ("on damp slack", "frequent", "leaves glaucous")
        )

    def test_stranger_caption_is_refused(self):
        with self.assertRaises(UnknownCaption):
            transcribe_sheet(house_template(), [("Soil pH", "6.5")])

    def test_bad_cell_is_refused(self):
        with self.assertRaises(CellRejected):
            transcribe_sheet(house_template(), [("Accession No.", "ten")])


class PlanTests(unittest.TestCase):
    def test_plan_follows_the_captions_then_fills_in_required(self):
        plan = plan_transcription(house_template(), ["Locality", "Acc. no"])
        self.assertEqual(plan, ("locality", "accession", "taxon", "collector"))

    def test_plan_refuses_a_stranger(self):
        with self.assertRaises(UnknownCaption):
            plan_transcription(house_template(), ["Colour"])


class CompletenessTests(unittest.TestCase):
    def test_full_sheet(self):
        record = transcribe_sheet(house_template(), SHEET)
        self.assertEqual(sheet_completeness(house_template(), record), 1.0)

    def test_half_a_sheet(self):
        record = transcribe_sheet(
            house_template(), [("Accession No.", "1"), ("Determination", "Rosa")]
        )
        self.assertEqual(sheet_completeness(house_template(), record), 0.5)


class ValueTests(unittest.TestCase):
    def test_blank_marks(self):
        self.assertTrue(is_blank("  illegible "))
        self.assertTrue(is_blank("--"))
        self.assertFalse(is_blank("0"))

    def test_partial_dates_survive(self):
        slot = house_template().slot("gathered_on")
        self.assertEqual(coerce_cell(slot, "1974"), "1974")
        self.assertEqual(coerce_cell(slot, "1974.06"), "1974-06")

    def test_render_round_trip(self):
        schema = house_template()
        self.assertEqual(render_cell(schema.slot("notes"), ("a", "b")), "a; b")
        self.assertEqual(render_cell(schema.slot("family"), None), "")


if __name__ == "__main__":
    unittest.main()
