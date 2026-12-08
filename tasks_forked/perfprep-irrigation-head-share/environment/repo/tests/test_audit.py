import unittest

import fixtures

from sluice import audit


class AuditTest(unittest.TestCase):
    def test_pinch_points(self):
        self.assertEqual(
            audit.pinch_points(fixtures.small(), 40), ["LAT-A1", "LAT-B1"]
        )

    def test_nothing_is_unreachable(self):
        self.assertEqual(audit.unreachable(fixtures.small()), [])

    def test_gate_notice(self):
        self.assertEqual(
            audit.gate_notice(fixtures.small(), "MAIN-B"), "MAIN-B runs at 50% of head"
        )


if __name__ == "__main__":
    unittest.main()
