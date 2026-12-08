import unittest

from blockloft.draft import draft_binds, draft_ok
from blockloft.purchase import Purchase
from blockloft.survey import inspect_strop


class SurveyTests(unittest.TestCase):
    def test_inspect_hit_and_miss(self):
        p = Purchase("sn", "snatch $cheek:sheave on $fall:rope")
        self.assertEqual(
            inspect_strop(p, "snatch nylon on dacron"),
            {"cheek": "nylon", "fall": "dacron"},
        )
        self.assertIsNone(inspect_strop(p, "snatch oak on dacron"))


class DraftTests(unittest.TestCase):
    def test_draft_ok_all_samples(self):
        recipe = "double $cheek:sheave [becket] on $fall:rope"
        self.assertTrue(
            draft_ok(
                recipe,
                [
                    "double lignum on manila",
                    "double lignum becket on manila",
                    "double bronze on wire",
                ],
            )
        )
        self.assertFalse(draft_ok(recipe, ["double lignum on manila", "nope"]))

    def test_draft_binds(self):
        self.assertEqual(
            draft_binds("single $block:block on $fall:rope", "single triple on hide"),
            {"block": "triple", "fall": "hide"},
        )


if __name__ == "__main__":
    unittest.main()
