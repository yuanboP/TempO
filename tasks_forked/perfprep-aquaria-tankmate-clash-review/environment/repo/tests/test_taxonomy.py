import unittest

from stocking import taxonomy


class TaxonomyTest(unittest.TestCase):
    def test_alias_resolves(self):
        self.assertEqual(taxonomy.canonical_id("Guppy"), "poecilia-reticulata")
        self.assertEqual(taxonomy.canonical_id("betta"), "betta-splendens")

    def test_canonical_id_is_idempotent(self):
        for species_id in taxonomy.SPECIES:
            self.assertEqual(taxonomy.canonical_id(species_id), species_id)

    def test_unknown_species(self):
        with self.assertRaises(taxonomy.UnknownSpecies):
            taxonomy.canonical_id("loch-ness-monster")

    def test_record_rejects_alias(self):
        with self.assertRaises(taxonomy.UnknownSpecies):
            taxonomy.record("guppy")

    def test_every_clade_resolves(self):
        for rec in taxonomy.SPECIES.values():
            for clade in rec.clades:
                self.assertIn(clade, taxonomy.CLADES)


if __name__ == "__main__":
    unittest.main()
