import unittest

from herbarium.catalogue import Catalogue
from herbarium.intake import collapse_batch, normalise_batch, shelve, summarise_batch
from herbarium.model import Sheet


def sheet(accession, taxon, tr=(), collector=""):
    return Sheet(accession=accession, taxon=taxon, traits=tuple(tr), collector=collector)


class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.batch = [
            sheet(" b1 ", "Carex nigra", ["tufted"], "Hale"),
            sheet("b2", "carex nigra", ["caespitose"], "Hale"),
            sheet("B3", "Betula pendula", ["weeping"], "Okonjo"),
        ]

    def test_normalise(self):
        self.assertEqual([s.accession for s in normalise_batch(self.batch)], ["B1", "B2", "B3"])

    def test_summary(self):
        summary = summarise_batch(self.batch)
        self.assertEqual(summary["sheets"], 3)
        self.assertEqual(summary["profiles"], 2)
        self.assertEqual(summary["collectors"], 2)

    def test_collapse(self):
        collapsed = collapse_batch(self.batch)
        self.assertEqual([s.accession for s in collapsed], ["B1", "B3"])

    def test_shelve(self):
        cat = Catalogue()
        shelved = shelve(cat, self.batch)
        self.assertEqual(len(shelved), 2)
        self.assertEqual(cat.accessions(), ["B1", "B3"])


if __name__ == "__main__":
    unittest.main()
