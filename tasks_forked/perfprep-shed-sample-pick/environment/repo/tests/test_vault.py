import unittest

from shedmill.errors import DraftError, UnknownDraftError
from shedmill.recipes import HERRINGBONE, TABBY
from shedmill.vault import DraftVault


class VaultTests(unittest.TestCase):
    def test_catalog_and_lookup(self):
        vault = DraftVault()
        draft = vault.catalog("tabby", TABBY)
        self.assertEqual(draft.title, "tabby")
        self.assertIs(vault.lookup("tabby"), draft)
        self.assertEqual(vault.names(), ("tabby",))

    def test_catalog_keeps_first_entry_for_a_name(self):
        vault = DraftVault()
        first = vault.catalog("peg", TABBY)
        again = vault.catalog("peg", HERRINGBONE)
        self.assertIs(first, again)
        self.assertEqual(vault.lookup("peg").title, "tabby")

    def test_two_names_hold_two_drafts(self):
        vault = DraftVault()
        a = vault.catalog("a", TABBY)
        b = vault.catalog("b", HERRINGBONE)
        self.assertIsNot(a, b)
        self.assertEqual(vault.lookup("b").title, "herringbone")

    def test_unknown_name(self):
        vault = DraftVault()
        with self.assertRaises(UnknownDraftError):
            vault.lookup("missing")

    def test_empty_name(self):
        vault = DraftVault()
        with self.assertRaises(DraftError):
            vault.catalog("  ", TABBY)

    def test_drop_removes_name(self):
        vault = DraftVault()
        vault.catalog("tabby", TABBY)
        vault.drop("tabby")
        with self.assertRaises(UnknownDraftError):
            vault.lookup("tabby")
        vault.catalog("tabby", HERRINGBONE)
        self.assertEqual(vault.lookup("tabby").title, "herringbone")

    def test_bad_recipe_is_not_kept(self):
        vault = DraftVault()
        with self.assertRaises(DraftError):
            vault.catalog("bad", "SHAFTS 2")
        self.assertEqual(vault.names(), ())


if __name__ == "__main__":
    unittest.main()
