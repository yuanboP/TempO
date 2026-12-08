import unittest

from ropewalk.yarns import by_fibre, catalogue, list_yarns


class YarnCatalogueTests(unittest.TestCase):
    def test_named_stock(self):
        manila = catalogue("manila")
        self.assertEqual(manila.fibre, "abaca")
        self.assertGreater(manila.diameter_mm, 0)

    def test_unknown_yarn(self):
        with self.assertRaises(KeyError):
            catalogue("nylon")

    def test_list_is_sorted(self):
        names = [yarn.name for yarn in list_yarns()]
        self.assertEqual(names, sorted(names))
        self.assertIn("hemp", names)

    def test_by_fibre(self):
        hemp = by_fibre("hemp")
        self.assertEqual(len(hemp), 1)
        self.assertEqual(hemp[0].name, "hemp")
        self.assertEqual(by_fibre("silk"), [])


if __name__ == "__main__":
    unittest.main()
