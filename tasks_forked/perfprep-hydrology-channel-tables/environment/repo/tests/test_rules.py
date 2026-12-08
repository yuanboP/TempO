import unittest

from stagecast.decode import FrameDecoder
from stagecast.rules import RuleSet, Threshold
from tests.fixtures import LAYOUT, RECORDS


class RuleSetTests(unittest.TestCase):
    def setUp(self):
        self.frames = FrameDecoder(LAYOUT).decode(RECORDS)

    def test_breaches_report_canonical_names(self):
        rules = RuleSet(LAYOUT, [Threshold("Stage Height", 1.5, "bank full")])
        breaches = rules.breaches(self.frames)
        self.assertEqual([b.stamp for b in breaches], [30])
        self.assertEqual(breaches[0].label, "stage_m")
        self.assertEqual(breaches[0].note, "bank full")

    def test_suspect_frames_are_skipped(self):
        rules = RuleSet(LAYOUT, [Threshold("flow", 9.0)])
        self.assertEqual([b.stamp for b in rules.breaches(self.frames)], [30])

    def test_unbound_labels(self):
        rules = RuleSet(LAYOUT, [Threshold("conductivity", 1.0)])
        self.assertEqual(rules.unbound(), ("conductivity",))
        self.assertEqual(rules.breaches(self.frames), [])


if __name__ == "__main__":
    unittest.main()
