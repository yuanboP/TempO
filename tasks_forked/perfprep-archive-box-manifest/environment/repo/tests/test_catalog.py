import unittest

from vaultworks import catalog


class RegisterTests(unittest.TestCase):
    def test_every_folio_sits_on_a_known_shelf(self):
        for entry in catalog.REGISTER.values():
            self.assertIn(entry.shelf, catalog.SHELVES)

    def test_shelf_of_matches_the_register(self):
        self.assertEqual(catalog.shelf_of("NA-001"), "north-a")
        self.assertEqual(catalog.shelf_of("SC-014"), "south-c")

    def test_unknown_reference_is_rejected(self):
        with self.assertRaises(catalog.UnknownFolio):
            catalog.folio("ZZ-999")

    def test_folios_on_returns_only_that_shelf(self):
        seated = catalog.folios_on("north-b")
        self.assertTrue(seated)
        self.assertTrue(all(entry.shelf == "north-b" for entry in seated))

    def test_transfer_box_spans_the_vault(self):
        box = catalog.box("T-14")
        self.assertEqual(len(box.refs), 36)
        self.assertEqual(
            sorted({catalog.shelf_of(ref) for ref in box.refs}), sorted(catalog.SHELVES)
        )


if __name__ == "__main__":
    unittest.main()
