import unittest

from atelier import blocks


SPEC = {
    "sizes": ["s", "m", "l"],
    "anchor": "m",
    "base": {"chest": 100.0, "waist": 90.0},
    "steps": {"chest": 4.0},
    "ease": 2.0,
}


class NormaliseTest(unittest.TestCase):
    def test_fills_every_point(self):
        norm = blocks.normalise(SPEC)
        self.assertEqual(sorted(norm["base"]), sorted(blocks.POINTS))
        self.assertEqual(norm["base"]["hip"], 0.0)

    def test_anchor_defaults_to_first_size(self):
        norm = blocks.normalise({"sizes": ["a", "b"]})
        self.assertEqual(norm["anchor"], "a")

    def test_rejects_unknown_point(self):
        with self.assertRaises(blocks.BlockError):
            blocks.normalise({"sizes": ["a"], "base": {"collar": 1.0}})

    def test_rejects_empty_run(self):
        with self.assertRaises(blocks.BlockError):
            blocks.normalise({"sizes": []})

    def test_rejects_anchor_outside_run(self):
        with self.assertRaises(blocks.BlockError):
            blocks.normalise({"sizes": ["a"], "anchor": "z"})


class RegisterTest(unittest.TestCase):
    def test_intern_is_stable_for_equal_specs(self):
        first = blocks.intern(SPEC)
        second = blocks.intern(dict(SPEC))
        self.assertEqual(first, second)

    def test_intern_separates_different_specs(self):
        other = dict(SPEC, ease=9.0)
        self.assertNotEqual(blocks.intern(SPEC), blocks.intern(other))

    def test_lookup_of_unknown_id(self):
        with self.assertRaises(blocks.BlockError):
            blocks.lookup("nothing/here")

    def test_house_blocks_are_registered(self):
        self.assertIn("house/shirt", blocks.names())
