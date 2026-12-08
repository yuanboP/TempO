import unittest

from cellar.intake import manifest_summary, manifest_vintages, parse_manifest


MANIFEST = """
# pallet 41
Ardenne | Clos du Vent | 2016 | bottle
Belmont | Cuvee Rouge | 2018 | magnum

Ardenne | Clos du Vent | 2019 | bottle
"""


class IntakeTests(unittest.TestCase):
    def test_parse_manifest_skips_blanks_and_comments(self):
        bottles = parse_manifest(MANIFEST)
        self.assertEqual(len(bottles), 3)
        self.assertEqual(bottles[1].format_ml, 1500)

    def test_summary(self):
        bottles = parse_manifest(MANIFEST)
        self.assertEqual(manifest_summary(bottles),
                         [("Ardenne", 2), ("Belmont", 1)])

    def test_vintages(self):
        bottles = parse_manifest(MANIFEST)
        self.assertEqual(manifest_vintages(bottles), [2016, 2018, 2019])


if __name__ == "__main__":
    unittest.main()
