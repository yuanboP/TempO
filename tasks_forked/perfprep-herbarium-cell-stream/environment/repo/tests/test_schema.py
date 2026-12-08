import unittest

from herbarium.errors import CaptionClash, UnknownCaption
from herbarium.schema import (
    SheetSchema,
    Slot,
    build_caption_index,
    fold_caption,
    resolve_caption,
)
from herbarium.templates import house_template, loan_template


class FoldCaptionTests(unittest.TestCase):
    def test_case_and_punctuation_fold_away(self):
        self.assertEqual(fold_caption("Collector's No."), "collector s no")
        self.assertEqual(fold_caption("COLLECTOR   S  NO"), "collector s no")

    def test_accents_fold_away(self):
        self.assertEqual(fold_caption("Récolté par"), "recolte par")


class CaptionIndexTests(unittest.TestCase):
    def test_aliases_reach_the_same_position(self):
        schema = house_template()
        index = schema.caption_index
        self.assertEqual(index[fold_caption("Accession No.")], 0)
        self.assertEqual(index[fold_caption("sheet number")], 0)

    def test_index_is_the_same_object_each_time(self):
        schema = house_template()
        self.assertIs(schema.caption_index, schema.caption_index)

    def test_clashing_captions_are_refused(self):
        slots = (Slot("a", "Locality"), Slot("b", "locality!"))
        with self.assertRaises(CaptionClash):
            build_caption_index(slots)

    def test_resolve_caption_matches_the_index(self):
        schema = house_template()
        self.assertEqual(resolve_caption(schema.slots, "Legit"), 3)

    def test_resolve_caption_rejects_strangers(self):
        schema = house_template()
        with self.assertRaises(UnknownCaption):
            resolve_caption(schema.slots, "Colour of corolla")


class SchemaShapeTests(unittest.TestCase):
    def test_required_keys(self):
        self.assertEqual(
            house_template().required_keys,
            ("accession", "taxon", "collector", "locality"),
        )

    def test_slot_lookup_by_key(self):
        self.assertEqual(house_template().slot("family").caption, "Family")

    def test_extend_keeps_the_original_intact(self):
        house = house_template()
        loan = loan_template()
        self.assertEqual(len(loan.slots), len(house.slots) + 2)
        self.assertNotIn("borrower", house.keys)

    def test_duplicate_keys_are_refused(self):
        with self.assertRaises(ValueError):
            SheetSchema("bad", (Slot("a", "One"), Slot("a", "Two")))

    def test_unknown_kind_is_refused(self):
        with self.assertRaises(ValueError):
            Slot("a", "One", kind="colour")


if __name__ == "__main__":
    unittest.main()
