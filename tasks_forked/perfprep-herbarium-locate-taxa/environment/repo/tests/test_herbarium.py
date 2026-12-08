
import unittest

from herbarium import Flora, Taxon, UnknownTaxon
from herbarium.determination import determine, ranks, sheets
from herbarium.locate import accessioned_before, first_named, sheet_of


def flora():
    return Flora([Taxon("Rosa canina", "species", "H-1", 1887),
                  Taxon("Rosa", "genus", "H-2"),
                  Taxon("Quercus robur", "species", "H-3", 1901)])


class TestFlora(unittest.TestCase):
    def test_named(self):
        self.assertEqual(flora().named("Rosa").rank, "genus")

    def test_unknown(self):
        with self.assertRaises(UnknownTaxon):
            flora().named("Nope")

    def test_first_accession_wins(self):
        f = Flora([Taxon("A", "genus", "H-1"), Taxon("A", "species", "H-9")])
        self.assertEqual(f.named("A").sheet, "H-1")

    def test_names_and_len(self):
        self.assertEqual(flora().names()[1], "Rosa")
        self.assertEqual(len(flora()), 3)


class TestDetermination(unittest.TestCase):
    def test_determine(self):
        self.assertEqual(determine(flora(), "Rosa canina").sheet, "H-1")

    def test_ranks(self):
        self.assertEqual(ranks(flora(), ["Rosa", "Nope"]), {"Rosa": "genus"})

    def test_sheets(self):
        self.assertEqual(sheets(flora(), ["Quercus robur", "Nope"]), ["H-3"])


class TestLocate(unittest.TestCase):
    def test_first_named(self):
        self.assertEqual(first_named(flora(), "Rosa").sheet, "H-2")

    def test_first_named_unknown(self):
        with self.assertRaises(UnknownTaxon):
            first_named(flora(), "Nope")

    def test_accessioned_before(self):
        self.assertEqual([t.name for t in accessioned_before(flora(), "Rosa")],
                         ["Rosa canina"])

    def test_accessioned_before_unknown(self):
        with self.assertRaises(UnknownTaxon):
            accessioned_before(flora(), "Nope")

    def test_sheet_of(self):
        self.assertEqual(sheet_of(flora(), "Quercus robur"), "H-3")


if __name__ == "__main__":
    unittest.main()
