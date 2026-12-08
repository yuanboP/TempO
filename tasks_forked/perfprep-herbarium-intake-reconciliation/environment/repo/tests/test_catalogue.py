import unittest

from herbarium.catalogue import (
    Catalogue,
    dedupe_sheets,
    group_by_profile,
    profile_counts,
)
from herbarium.model import Sheet


def sheet(accession, taxon, tr=()):
    return Sheet(accession=accession, taxon=taxon, traits=tuple(tr))


class CatalogueTests(unittest.TestCase):
    def setUp(self):
        self.sheets = [
            sheet("A3", "Carex nigra", ["tufted"]),
            sheet("A1", "carex NIGRA", ["caespitose"]),
            sheet("A2", "Salix alba", ["downy"]),
        ]

    def test_shelf_order(self):
        cat = Catalogue(self.sheets)
        self.assertEqual([s.accession for s in cat.shelf_order()], ["A1", "A2", "A3"])
        self.assertEqual(len(cat), 3)

    def test_add_and_iterate(self):
        cat = Catalogue()
        cat.add(self.sheets[0])
        cat.extend(self.sheets[1:])
        self.assertEqual(cat.accessions(), ["A3", "A1", "A2"])
        self.assertEqual(list(cat), self.sheets)

    def test_dedupe_keeps_first(self):
        kept = dedupe_sheets(self.sheets)
        self.assertEqual([s.accession for s in kept], ["A3", "A2"])

    def test_grouping(self):
        groups = group_by_profile(self.sheets)
        self.assertEqual(len(groups), 2)
        self.assertEqual(sorted(profile_counts(self.sheets).values()), [1, 2])


if __name__ == "__main__":
    unittest.main()
