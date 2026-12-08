import unittest

from blockloft.reeve import RecipeError, compile_reeve, reeve_matches


class CompileTests(unittest.TestCase):
    def test_literal_only(self):
        compiled = compile_reeve("single whip on manila")
        self.assertEqual(compiled.match("single whip on manila"), {})
        self.assertIsNone(compiled.match("single whip on hemp"))
        self.assertIsNone(compiled.match("single whip"))

    def test_capture(self):
        compiled = compile_reeve("luff $n:parts $cheek:sheave on $fall:rope")
        self.assertEqual(
            compiled.match("luff 3 lignum on manila"),
            {"n": "3", "cheek": "lignum", "fall": "manila"},
        )
        self.assertIsNone(compiled.match("luff 3 oak on manila"))
        self.assertIsNone(compiled.match("luff nine lignum on manila"))

    def test_optional_present_and_absent(self):
        compiled = compile_reeve("gun tackle $cheek:sheave [becket] on $fall:rope")
        self.assertEqual(
            compiled.match("gun tackle bronze becket on dacron"),
            {"cheek": "bronze", "fall": "dacron"},
        )
        self.assertEqual(
            compiled.match("gun tackle bronze on dacron"),
            {"cheek": "bronze", "fall": "dacron"},
        )
        self.assertIsNone(compiled.match("gun tackle bronze pin on dacron"))

    def test_alternation(self):
        compiled = compile_reeve("watch (tackle|purchase) $cheek:sheave on $fall:rope")
        self.assertEqual(
            compiled.match("watch tackle elm on hemp"),
            {"cheek": "elm", "fall": "hemp"},
        )
        self.assertEqual(
            compiled.match("watch purchase elm on hemp"),
            {"cheek": "elm", "fall": "hemp"},
        )
        self.assertIsNone(compiled.match("watch runner elm on hemp"))

    def test_repeated_name_must_agree(self):
        compiled = compile_reeve("$fall:rope to $fall:rope")
        self.assertEqual(compiled.match("manila to manila"), {"fall": "manila"})
        self.assertIsNone(compiled.match("manila to hemp"))

    def test_unknown_kind(self):
        with self.assertRaises(RecipeError):
            compile_reeve("luff $n:fathom on manila")

    def test_empty_recipe(self):
        with self.assertRaises(RecipeError):
            compile_reeve("   ")

    def test_unbalanced(self):
        with self.assertRaises(RecipeError):
            compile_reeve("luff [becket on manila")

    def test_reeve_matches_helper(self):
        binds = reeve_matches(
            "single $block:block on $fall:rope",
            "single snatch on hide",
        )
        self.assertEqual(binds, {"block": "snatch", "fall": "hide"})


if __name__ == "__main__":
    unittest.main()
