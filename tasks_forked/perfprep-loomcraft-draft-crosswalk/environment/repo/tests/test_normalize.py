import unittest

from loomcraft.drafts import Draft
from loomcraft.normalize import canonical_form, canonical_forms


class CanonicalTests(unittest.TestCase):
    def test_relabelled_draft_has_same_form(self):
        base = Draft("twill", 4, (0, 1, 2, 3, 0, 1), (0, 1))
        self.assertEqual(canonical_form(base), canonical_form(base.relabelled(2)))

    def test_reversed_reading_has_same_form(self):
        base = Draft("plain", 4, (0, 1, 2, 3), ())
        mirrored = Draft("plain-m", 4, (0, 3, 2, 1), ())
        self.assertEqual(canonical_form(base), canonical_form(mirrored))

    def test_different_treadling_is_a_different_form(self):
        a = Draft("a", 4, (0, 1, 2, 3), (0, 1))
        b = Draft("b", 4, (0, 1, 2, 3), (1, 0))
        self.assertNotEqual(canonical_form(a), canonical_form(b))

    def test_batch_matches_one_at_a_time(self):
        drafts = [
            Draft("a", 4, (0, 1, 2, 3), (0,)),
            Draft("b", 6, (0, 2, 4, 1), (1,)),
            Draft("c", 3, (0, 1, 1, 2), ()),
        ]
        self.assertEqual(canonical_forms(drafts), [canonical_form(d) for d in drafts])

    def test_empty_batch(self):
        self.assertEqual(canonical_forms([]), [])

    def test_threading_is_validated(self):
        with self.assertRaises(ValueError):
            Draft("bad", 2, (0, 1, 2))


if __name__ == "__main__":
    unittest.main()
