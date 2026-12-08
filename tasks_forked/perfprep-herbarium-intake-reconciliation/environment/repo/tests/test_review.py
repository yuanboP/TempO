import unittest

from herbarium.model import Sheet
from herbarium.review import (
    check_pair,
    duplicate_clusters,
    orphan_profiles,
    taxon_disagreements,
)


def sheet(accession, taxon, tr=()):
    return Sheet(accession=accession, taxon=taxon, traits=tuple(tr))


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.sheets = [
            sheet("A1", "Carex nigra", ["tufted"]),
            sheet("A2", "Carex Nigra", ["caespitose"]),
            sheet("A3", "Salix alba", ["glabrous"]),
        ]

    def test_check_pair(self):
        self.assertTrue(check_pair(self.sheets[0], self.sheets[1]))
        self.assertFalse(check_pair(self.sheets[0], self.sheets[2]))

    def test_clusters(self):
        clusters = duplicate_clusters(self.sheets)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(len(clusters[0]), 2)

    def test_disagreements(self):
        found = taxon_disagreements(self.sheets)
        self.assertEqual(list(found.values()), [["Carex Nigra", "Carex nigra"]])

    def test_orphans(self):
        self.assertEqual(len(orphan_profiles(self.sheets)), 1)


if __name__ == "__main__":
    unittest.main()
