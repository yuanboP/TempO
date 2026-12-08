import unittest

from haulage import lint
from haulage.catalog import load_rules
from haulage.rules import Rule


class LintTest(unittest.TestCase):
    def test_published_table_is_clean(self):
        rules = load_rules()
        self.assertEqual(lint.unmatched_examples(rules), [])
        self.assertEqual(lint.duplicate_codes(rules), [])
        self.assertEqual(lint.malformed_selectors(rules), [])

    def test_detects_bad_example(self):
        bad = Rule("X-1", "US-CA>US-*", "ground", 0.0, 1.0, ("GB-LND", "US-NY"))
        self.assertEqual(lint.unmatched_examples([bad]), ["X-1"])

    def test_detects_duplicates(self):
        rule = Rule("X-2", "*>*", "any", 0.0, 1.0, ("A", "B"))
        self.assertEqual(lint.duplicate_codes([rule, rule]), ["X-2"])

    def test_detects_malformed(self):
        bad = Rule("X-3", "US-CA", "any", 0.0, 1.0, ("US-CA", "US-NY"))
        self.assertEqual(lint.malformed_selectors([bad]), ["X-3"])


if __name__ == "__main__":
    unittest.main()
