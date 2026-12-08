import unittest

from patchbay import errors, tables
from patchbay.rack import Jack, Module, Rack
from tests.fixtures import studio_rack


class TableTest(unittest.TestCase):
    def setUp(self):
        tables.forget()

    def test_every_jack_is_present(self):
        table = tables.jack_table(studio_rack())
        self.assertEqual(len(table), 12)
        self.assertEqual(table["vcf out"].module, "filter")
        self.assertEqual(table["vcf out"].slot, 1)

    def test_labels_are_normalized(self):
        table = tables.jack_table(studio_rack())
        self.assertIn("main l", table)
        self.assertNotIn("Main L", table)

    def test_table_is_stable_per_revision(self):
        rack = studio_rack()
        self.assertIs(tables.jack_table(rack), tables.jack_table(rack))

    def test_new_revision_gets_its_own_table(self):
        rack = studio_rack()
        grown = rack.with_module(Module(9, "vca", (Jack("VCA Out", "out", "audio"),)))
        self.assertNotIn("vca out", tables.jack_table(rack))
        self.assertIn("vca out", tables.jack_table(grown))

    def test_duplicate_label(self):
        rack = Rack("dupe", [
            Module(0, "a", (Jack("Tap", "out", "cv"),)),
            Module(1, "b", (Jack(" tap ", "in", "cv"),)),
        ])
        with self.assertRaises(errors.DuplicateLabel):
            tables.build_jack_table(rack)

    def test_forget_one_rack(self):
        rack = studio_rack()
        first = tables.jack_table(rack)
        tables.forget(rack)
        self.assertIsNot(first, tables.jack_table(rack))


if __name__ == "__main__":
    unittest.main()
