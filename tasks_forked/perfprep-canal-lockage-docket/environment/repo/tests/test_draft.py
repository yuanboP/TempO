import unittest

from lockside.draft import craft_exceeding_draft
from lockside.waterway import seed_flight


class DraftTests(unittest.TestCase):
    def test_flags_deep_craft_only(self):
        _office, cottage, chambers, _pounds = seed_flight(n_chambers=2)
        flagged = craft_exceeding_draft(chambers[0], cottage)
        self.assertEqual([c.id for c in flagged], ["K0-d"])

    def test_ignores_other_pounds(self):
        _office, cottage, chambers, _pounds = seed_flight(n_chambers=2)
        flagged = craft_exceeding_draft(chambers[1], cottage)
        self.assertEqual([c.id for c in flagged], ["K1-d"])


if __name__ == "__main__":
    unittest.main()
