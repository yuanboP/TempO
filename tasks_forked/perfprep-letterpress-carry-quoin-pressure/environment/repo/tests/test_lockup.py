import unittest

from formeworks.chase import Chase, Sort
from formeworks.lockup import (
    DEFAULT_PRESSURE,
    label,
    pressure_at,
    slack_notes,
    sort_for,
    tighten,
    unlock,
)


def sample():
    return Chase(
        "forme-a",
        [
            Sort("Head Rule", "brass", pressure=0.40, wear=3),
            Sort("Body 12pt", "caslon", pressure=0.25, wear=1),
            Sort("Foot Rule", "brass", pressure=0.55, wear=9),
        ],
    )


class LockupTest(unittest.TestCase):
    def test_sort_for_folds(self):
        chase = sample()
        self.assertIs(sort_for(chase, "head-rule"), chase.sorts[0])
        self.assertIsNone(sort_for(chase, "quoin"))

    def test_pressure_at_defaults(self):
        chase = sample()
        self.assertAlmostEqual(pressure_at(chase, "FOOT_RULE"), 0.55)
        self.assertAlmostEqual(pressure_at(chase, "nothing"), DEFAULT_PRESSURE)

    def test_tighten_clamps(self):
        chase = sample()
        self.assertAlmostEqual(tighten(chase, "body 12pt", 0.10), 0.35)
        self.assertAlmostEqual(tighten(chase, "body 12pt", 5.0), 0.95)
        self.assertRaises(KeyError, tighten, chase, "absent", 0.1)

    def test_unlock_clears_index(self):
        chase = sample()
        self.assertIn("head/rule", chase.index())
        gone = unlock(chase, "The Head Rule")
        self.assertEqual(gone.body, "brass")
        self.assertNotIn("head/rule", chase.index())
        self.assertRaises(KeyError, unlock, chase, "head rule")

    def test_label(self):
        self.assertEqual(label(Sort("Body 12pt", "caslon")), "body 12pt")

    def test_slack_notes(self):
        notes = slack_notes(sample())
        self.assertEqual(len(notes), 1)
        self.assertIn("body 12pt", notes[0])


if __name__ == "__main__":
    unittest.main()
