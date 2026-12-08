import unittest

from observatory.catalog import Catalog
from observatory.plans import build_plan
from observatory.validation import unreachable_filters, validate_plan

ENTRIES = [
    ("open", "HD 10000", 60, "V"),
    ("blink", "HD 10007", 1, "R"),
]


class ValidationTests(unittest.TestCase):
    def test_short_exposure_is_reported(self):
        plan = build_plan("2026-04-02", "Cerro Pardo", ENTRIES)
        problems = validate_plan(plan, Catalog(), magnitude_limit=99.0)
        self.assertEqual(problems, ["blink: exposure is too short"])

    def test_faint_targets_are_reported(self):
        plan = build_plan("2026-04-02", "Cerro Pardo", ENTRIES)
        problems = validate_plan(plan, Catalog(), magnitude_limit=0.0)
        self.assertEqual(len([p for p in problems if "fainter" in p]), 2)

    def test_unreachable_filters(self):
        plan = build_plan("2026-04-02", "Cerro Pardo", ENTRIES)
        self.assertEqual(unreachable_filters(plan, ["V"]), ["R"])

    def test_plan_integration(self):
        plan = build_plan("2026-04-02", "Cerro Pardo", ENTRIES)
        self.assertEqual(plan.integration(), 61)


if __name__ == "__main__":
    unittest.main()
