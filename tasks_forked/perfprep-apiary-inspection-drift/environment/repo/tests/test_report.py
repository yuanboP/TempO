import unittest

from apiary import (
    DriftEntry,
    Frame,
    reconcile_inspection,
    render_drift,
    render_reconciliation,
    summarise,
)


class RenderDriftTest(unittest.TestCase):
    def test_lines(self):
        entries = [
            DriftEntry("A1", 0, 0, False),
            DriftEntry("A3", 2, 1, False),
            DriftEntry("A2", 1, 2, True),
            DriftEntry("B7", None, 3, False),
        ]
        self.assertEqual(
            render_drift(entries),
            ["A1 held 0", "A3 2 -> 1", "A2 1 -> 2 (comb)", "B7 new at 3"],
        )

    def test_new_frame_can_note_comb(self):
        self.assertEqual(render_drift([DriftEntry("Q", None, 4, True)]), ["Q new at 4 (comb)"])

    def test_empty(self):
        self.assertEqual(render_drift([]), [])


class RenderReconciliationTest(unittest.TestCase):
    def test_lines(self):
        previous = [Frame("A1", 0), Frame("A2", 1)]
        incoming = [Frame("A2", 0), Frame("A9", 1)]
        r = reconcile_inspection(previous, incoming)
        self.assertEqual(render_reconciliation(r), ["+ A9", "- A1", "~ A2 1 -> 0"])
        self.assertEqual(summarise(r), "1 added, 1 removed, 1 moved")

    def test_no_change(self):
        previous = [Frame("A1", 0)]
        r = reconcile_inspection(previous, list(previous))
        self.assertEqual(render_reconciliation(r), ["no change"])


if __name__ == "__main__":
    unittest.main()
