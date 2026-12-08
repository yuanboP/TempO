import unittest

from oast.varieties import CODES, normalize


class NormalizeTests(unittest.TestCase):
    def test_codes_pass_through(self):
        for code in CODES:
            self.assertEqual(normalize(code), code)
            self.assertEqual(normalize(code.lower()), code)

    def test_common_names(self):
        self.assertEqual(normalize("Fuggle"), "FUG")
        self.assertEqual(normalize("east kent goldings"), "EKG")
        self.assertEqual(normalize("Northern Brewer"), "NBR")
        self.assertEqual(normalize("Bramling Cross"), "BRO")

    def test_unknown_stays_normalized_token(self):
        self.assertEqual(normalize("Mystery Hop"), "MYSTERYHOP")


if __name__ == "__main__":
    unittest.main()
