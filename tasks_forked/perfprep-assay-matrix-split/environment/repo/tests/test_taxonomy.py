import unittest

from assaylab import Descriptor, UNCLASSIFIED, default_taxonomy


class ResolveTests(unittest.TestCase):
    def setUp(self):
        self.taxonomy = default_taxonomy()

    def test_alias_chain_settles(self):
        self.assertEqual(
            self.taxonomy.resolve(Descriptor("H2O", "as-received", 1)),
            "matrix/aqueous-direct",
        )

    def test_dilution_bound_is_inclusive(self):
        self.assertEqual(
            self.taxonomy.resolve(Descriptor("water", "direct", 4)),
            "matrix/aqueous-direct",
        )
        self.assertEqual(
            self.taxonomy.resolve(Descriptor("water", "direct", 5)),
            UNCLASSIFIED,
        )

    def test_wildcard_prep(self):
        self.assertEqual(
            self.taxonomy.resolve(Descriptor("stack", "sx", 5)),
            "matrix/gas-loop",
        )

    def test_unknown_material(self):
        self.assertEqual(
            self.taxonomy.resolve(Descriptor("mystery-goo", "direct", 1)),
            UNCLASSIFIED,
        )

    def test_resolve_many_matches_resolve(self):
        descriptors = [
            Descriptor("sediment", "acid", 300),
            Descriptor("plasma", "neat", 1),
            Descriptor("sediment", "acid", 300),
        ]
        self.assertEqual(
            self.taxonomy.resolve_many(descriptors),
            [self.taxonomy.resolve(d) for d in descriptors],
        )


if __name__ == "__main__":
    unittest.main()
