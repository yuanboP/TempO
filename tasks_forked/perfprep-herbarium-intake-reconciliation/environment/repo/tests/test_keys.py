import unittest

from herbarium import traits
from herbarium.keys import KeyTable, profile_key, same_profile
from herbarium.model import Sheet


def sheet(accession, taxon, tr=()):
    return Sheet(accession=accession, taxon=taxon, traits=tuple(tr))


class TraitTests(unittest.TestCase):
    def test_synonyms_collapse(self):
        self.assertEqual(traits.resolve("Pubescent"), "hairy")
        self.assertEqual(traits.resolve("GLABROUS"), "smooth")

    def test_expansion_adds_implied(self):
        self.assertEqual(traits.expand(["villous"]), ["hairy", "indumentum"])

    def test_taxon_normalisation(self):
        self.assertEqual(traits.normalise_taxon("  Carex   Nigra "), "carex nigra")


class KeyTests(unittest.TestCase):
    def test_dialects_share_a_key(self):
        left = sheet("A1", "Carex nigra", ["pubescent", "caespitose"])
        right = sheet("A2", "carex   NIGRA", ["Tufted", "villous"])
        self.assertEqual(profile_key(left), profile_key(right))
        self.assertTrue(same_profile(left, right))

    def test_different_taxa_differ(self):
        left = sheet("A1", "Carex nigra", ["tufted"])
        right = sheet("A2", "Salix alba", ["tufted"])
        self.assertFalse(same_profile(left, right))

    def test_table_answers_for_its_batch(self):
        sheets = [sheet("A1", "Carex nigra", ["tufted"]), sheet("A2", "Salix alba", [])]
        table = KeyTable(sheets)
        self.assertEqual(len(table), 2)
        self.assertEqual(table.key_for(sheets[0]), profile_key(sheets[0]))
        self.assertEqual(len(table.distinct()), 2)

    def test_table_answers_for_strangers(self):
        table = KeyTable([])
        stranger = sheet("Z9", "Betula pendula", ["weeping"])
        self.assertEqual(table.key_for(stranger), profile_key(stranger))
        self.assertIn(stranger, table)


if __name__ == "__main__":
    unittest.main()
