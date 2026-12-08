import unittest

from herbarium.curation import (
    adopt_caption,
    apply_corrections,
    label_lines,
    merge_annotations,
    missing_required,
    strike_captions,
)
from herbarium.errors import UnknownCaption
from herbarium.templates import house_template
from herbarium.transcribe import transcribe_sheet

BASE = [
    ("Accession No.", "77"),
    ("Determination", "Rosa canina L."),
    ("Collected by", "H. Vaughan"),
    ("Locality", "Chalk bank, Wye"),
]


def base_record():
    return transcribe_sheet(house_template(), BASE)


class MergeTests(unittest.TestCase):
    def test_annotation_fills_an_empty_slot(self):
        merged = merge_annotations(
            house_template(), base_record(), {"Nat. Ord.": "Rosaceae"}
        )
        self.assertEqual(merged["family"], "Rosaceae")

    def test_annotation_leaves_a_filled_slot_alone(self):
        merged = merge_annotations(
            house_template(), base_record(), {"Locality": "elsewhere"}
        )
        self.assertEqual(merged["locality"], "Chalk bank, Wye")

    def test_repeatable_slots_grow(self):
        record = merge_annotations(
            house_template(), base_record(), {"Det.": "J. Pryce"}
        )
        record = merge_annotations(house_template(), record, {"Det.": "A. Owen"})
        self.assertEqual(record["determiners"], ("J. Pryce", "A. Owen"))

    def test_stranger_caption_is_refused(self):
        with self.assertRaises(UnknownCaption):
            merge_annotations(house_template(), base_record(), {"Colour": "pink"})


class CorrectionTests(unittest.TestCase):
    def test_corrections_overwrite(self):
        corrected = apply_corrections(
            house_template(), base_record(), [("Species", "Rosa arvensis Huds.")]
        )
        self.assertEqual(corrected["taxon"], "Rosa arvensis Huds.")

    def test_striking_empties_a_slot(self):
        struck = strike_captions(house_template(), base_record(), ["Determination"])
        self.assertIsNone(struck["taxon"])

    def test_striking_a_list_slot_empties_to_a_tuple(self):
        record = merge_annotations(
            house_template(), base_record(), {"Remarks": "scrambling"}
        )
        struck = strike_captions(house_template(), record, ["Field notes"])
        self.assertEqual(struck["notes"], ())


class AuditTests(unittest.TestCase):
    def test_missing_required(self):
        record = transcribe_sheet(house_template(), [("Accession No.", "77")])
        self.assertEqual(
            missing_required(house_template(), record),
            ("taxon", "collector", "locality"),
        )

    def test_label_lines_skip_empty_slots(self):
        lines = label_lines(house_template(), base_record())
        self.assertEqual(
            lines,
            (
                "Accession No.: 77",
                "Determination: Rosa canina L.",
                "Collected by: H. Vaughan",
                "Locality: Chalk bank, Wye",
            ),
        )


class AdoptTests(unittest.TestCase):
    def test_adopted_caption_resolves(self):
        schema = adopt_caption(house_template(), "Standort", "locality")
        record = transcribe_sheet(schema, [("Standort", "Wye")])
        self.assertEqual(record["locality"], "Wye")

    def test_original_schema_is_untouched(self):
        adopt_caption(house_template(), "Standort", "locality")
        with self.assertRaises(UnknownCaption):
            transcribe_sheet(house_template(), [("Standort", "Wye")])


if __name__ == "__main__":
    unittest.main()
