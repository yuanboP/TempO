import unittest

from loomcraft.drafts import Draft
from loomcraft.normalize import canonical_form
from loomcraft.registry import Registry


def sample():
    return [
        Draft("goose-eye", 4, (0, 1, 2, 3, 2, 1), (0, 1)),
        Draft("goose-eye-copy", 4, (1, 2, 3, 0, 3, 2), (0, 1)),
        Draft("rosepath", 4, (0, 1, 2, 1), (0,)),
    ]


class RegistryTests(unittest.TestCase):
    def test_lookup_returns_every_carrier_in_order(self):
        drafts = sample()
        reg = Registry(drafts)
        found = reg.lookup(canonical_form(drafts[0]))
        self.assertEqual([d.name for d in found], ["goose-eye", "goose-eye-copy"])

    def test_lookup_of_absent_form(self):
        reg = Registry(sample())
        stranger = Draft("stranger", 5, (0, 1, 2, 3, 4), ())
        self.assertEqual(reg.lookup(canonical_form(stranger)), ())

    def test_families(self):
        reg = Registry(sample())
        families = reg.families()
        self.assertEqual(len(families), 1)
        self.assertEqual({d.name for d in families[0]}, {"goose-eye", "goose-eye-copy"})

    def test_adding_refreshes_the_answer(self):
        drafts = sample()
        reg = Registry(drafts[:1])
        self.assertEqual(reg.families(), [])
        reg.add(drafts[1])
        self.assertEqual(len(reg.families()), 1)
        self.assertEqual(len(reg), 2)


if __name__ == "__main__":
    unittest.main()
