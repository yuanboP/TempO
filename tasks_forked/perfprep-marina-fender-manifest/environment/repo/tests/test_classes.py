import unittest

from marina.classes import ClassRegister, build_profile, read_profile, sheet_codes


class ClassSheetTest(unittest.TestCase):
    def test_every_code_parses(self):
        for code in sheet_codes():
            profile = build_profile(code)
            self.assertEqual(profile.code, code)
            self.assertIn(profile.hull, {"mono", "multi", "motor"})
            self.assertTrue(profile.tags)

    def test_register_returns_the_same_profile(self):
        register = ClassRegister()
        self.assertIs(register.profile("cat-38"), register.profile("CAT-38"))

    def test_read_profile_matches_register(self):
        self.assertEqual(read_profile("ketch-31"), ClassRegister().profile("ketch-31"))

    def test_unknown_code(self):
        with self.assertRaises(KeyError):
            build_profile("skiff-9")


if __name__ == "__main__":
    unittest.main()
