import unittest

from loomcraft.concordance import is_registered, shared_forms, unmatched
from loomcraft.drafts import Draft
from loomcraft.normalize import canonical_form
from loomcraft.registry import Registry


LOCAL = [
    Draft("mine-1", 4, (0, 1, 2, 3, 2, 1), (0, 1)),
    Draft("mine-2", 4, (0, 1, 2, 1), (0,)),
    Draft("mine-3", 6, (0, 2, 4, 5), (1,)),
]

ARCHIVE = [
    Draft("arch-1", 4, (2, 3, 0, 1, 0, 3), (0, 1)),
    Draft("arch-2", 5, (0, 1, 2, 3, 4), ()),
]


class ConcordanceTests(unittest.TestCase):
    def test_shared_forms(self):
        self.assertEqual(shared_forms(LOCAL, ARCHIVE), [canonical_form(LOCAL[0])])

    def test_shared_forms_are_not_repeated(self):
        doubled = LOCAL + [LOCAL[0]]
        self.assertEqual(len(shared_forms(doubled, ARCHIVE)), 1)

    def test_unmatched(self):
        self.assertEqual([d.name for d in unmatched(LOCAL, ARCHIVE)], ["mine-2", "mine-3"])

    def test_unmatched_against_nothing(self):
        self.assertEqual(len(unmatched(LOCAL, [])), 3)

    def test_is_registered(self):
        reg = Registry(ARCHIVE)
        self.assertTrue(is_registered(LOCAL[0], reg))
        self.assertFalse(is_registered(LOCAL[1], reg))


if __name__ == "__main__":
    unittest.main()
