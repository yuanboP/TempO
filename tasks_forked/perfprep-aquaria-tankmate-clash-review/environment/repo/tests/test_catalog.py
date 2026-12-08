import unittest

from stocking import catalog


class CatalogTest(unittest.TestCase):
    def test_describe(self):
        info = catalog.describe_species("Bristlenose")
        self.assertEqual(info["species_id"], "ancistrus-cirrhosus")
        self.assertIn("algae-grazer", info["traits"])

    def test_search_by_trait(self):
        found = catalog.search_by_trait("long-finned")
        self.assertIn("betta-splendens", found)
        self.assertIn("poecilia-reticulata", found)

    def test_temperature_overlap(self):
        self.assertEqual(catalog.temperature_overlap(["neon-tetra", "bronze-cory"]), (22, 25))
        self.assertIsNone(
            catalog.temperature_overlap(["sewellia-lineolata", "mikrogeophagus-ramirezi"]))


if __name__ == "__main__":
    unittest.main()
