import unittest

from glasshouse.selectors import (
    SelectorError,
    compile_selector,
    normalise_tags,
)


class NormaliseTests(unittest.TestCase):
    def test_folds_case_and_whitespace(self):
        self.assertEqual(normalise_tags([" Bay.3 ", "WARM"]), frozenset({"bay.3", "warm"}))

    def test_drops_blanks(self):
        self.assertEqual(normalise_tags(["", "   ", "dry"]), frozenset({"dry"}))


class CompileTests(unittest.TestCase):
    def test_glob_star(self):
        sel = compile_selector("bay.*")
        self.assertTrue(sel.test(normalise_tags(["bay.11"])))
        self.assertFalse(sel.test(normalise_tags(["shed.11"])))

    def test_single_char(self):
        sel = compile_selector("leaf?")
        self.assertTrue(sel.test(normalise_tags(["leafa"])))
        self.assertFalse(sel.test(normalise_tags(["leafab"])))

    def test_all_terms_required(self):
        sel = compile_selector("bay.* warm")
        self.assertTrue(sel.test(normalise_tags(["bay.1", "warm"])))
        self.assertFalse(sel.test(normalise_tags(["bay.1"])))

    def test_brace_alternation(self):
        sel = compile_selector("bay.{1,2}")
        self.assertTrue(sel.test(normalise_tags(["bay.2"])))
        self.assertFalse(sel.test(normalise_tags(["bay.3"])))

    def test_negation(self):
        sel = compile_selector("bay.* !vented")
        self.assertTrue(sel.test(normalise_tags(["bay.1"])))
        self.assertFalse(sel.test(normalise_tags(["bay.1", "vented"])))

    def test_source_is_kept(self):
        self.assertEqual(compile_selector("  bay.*  ").source, "bay.*")

    def test_rejects_empty(self):
        with self.assertRaises(SelectorError):
            compile_selector("   ")

    def test_rejects_illegal_characters(self):
        with self.assertRaises(SelectorError):
            compile_selector("bay/3")

    def test_rejects_non_string(self):
        with self.assertRaises(SelectorError):
            compile_selector(None)


if __name__ == "__main__":
    unittest.main()
