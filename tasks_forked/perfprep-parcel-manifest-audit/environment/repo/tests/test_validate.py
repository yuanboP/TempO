import unittest

from parcelyard.manifest import ManifestError, parse_manifest
from parcelyard.rules import load_rules
from parcelyard.validate import check_specs, rejected_examples, shared_fields


class ValidateTest(unittest.TestCase):
    def test_check_specs(self):
        problems = check_specs([("ok", "NA/US/:state"), ("bad", "NA/*/US")])
        self.assertEqual([p[0] for p in problems], ["bad"])

    def test_rejected_examples(self):
        rejected = rejected_examples(
            "NA/US/:state/#lot",
            ["na/us/alpha/12", "na/us/alpha/west", "na/ca/alpha/12"],
        )
        self.assertEqual(rejected, ["na/us/alpha/west", "na/ca/alpha/12"])

    def test_shared_fields(self):
        self.assertEqual(
            shared_fields(["NA/US/:state/:city", "NA/CA/:state/#lot"]),
            {"state"},
        )
        self.assertEqual(shared_fields([]), set())


class RulesTest(unittest.TestCase):
    def test_load_rules(self):
        rules = load_rules([("r1", "NA/US/:state", "BIN-1", 10)])
        self.assertEqual(rules[0].fields, ("state",))
        self.assertFalse(rules[0].open_tail)
        self.assertEqual(rules[0].matcher.match("NA/US/ALPHA"), {"state": "ALPHA"})


class ManifestTest(unittest.TestCase):
    def test_bad_lines(self):
        for text in ("P1 | na/us/alpha", "P1 | na/us/alpha | heavy", " | na/us | 10"):
            with self.assertRaises(ManifestError):
                parse_manifest(text)

    def test_skips_comments(self):
        self.assertEqual(parse_manifest("# hi\n\nP1 | na/us | 5")[0].barcode, "P1")


if __name__ == "__main__":
    unittest.main()
