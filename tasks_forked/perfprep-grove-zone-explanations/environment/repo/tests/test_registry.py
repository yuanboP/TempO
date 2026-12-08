import unittest

from grove.registry import RulesetRegistry

SOURCE = "when moisture < 30 then water 6\notherwise hold\n"
OTHER = "when temp > 25 then water 3\notherwise hold\n"


class RegistryTest(unittest.TestCase):
    def test_same_text_gives_same_ruleset(self):
        registry = RulesetRegistry()
        self.assertIs(registry.acquire(SOURCE), registry.acquire(SOURCE))

    def test_different_text_gives_different_rulesets(self):
        registry = RulesetRegistry()
        self.assertIsNot(registry.acquire(SOURCE), registry.acquire(OTHER))
        self.assertEqual(len(registry), 2)

    def test_discard_and_clear(self):
        registry = RulesetRegistry()
        registry.acquire(SOURCE)
        registry.acquire(OTHER)
        registry.discard(SOURCE)
        self.assertEqual(registry.known(), [OTHER])
        registry.clear()
        self.assertEqual(len(registry), 0)


if __name__ == "__main__":
    unittest.main()
