import unittest

from stocking import taxonomy, traits


class TraitsTest(unittest.TestCase):
    def test_inherits_from_ancestors(self):
        sig = traits.signature_for("tiger-barb")
        self.assertIn("fin-nipper", sig)
        self.assertIn("shoaling", sig)
        self.assertIn("gill-breather", sig)

    def test_own_traits_included(self):
        self.assertIn("long-finned", traits.signature_for("guppy"))

    def test_map_matches_single(self):
        ids = sorted(taxonomy.SPECIES)
        table = traits.signature_map(ids)
        for species_id in ids:
            self.assertEqual(table.of(species_id), traits.signature_for(species_id))

    def test_map_requires_canonical_ids(self):
        with self.assertRaises(taxonomy.UnknownSpecies):
            traits.signature_map(["guppy"])

    def test_carrying(self):
        table = traits.signature_map(sorted(taxonomy.SPECIES))
        self.assertIn("neocaridina-davidi", table.carrying("invertebrate"))
        self.assertNotIn("neocaridina-davidi", table.carrying("gill-breather"))

    def test_unknown_clade(self):
        with self.assertRaises(taxonomy.UnknownClade):
            traits.expand_lineage("chondrichthyes")


if __name__ == "__main__":
    unittest.main()
