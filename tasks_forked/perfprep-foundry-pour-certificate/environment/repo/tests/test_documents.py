import unittest

from crucible import assay
from crucible.documents import DocumentDesk
from crucible.foundry import Foundry
from crucible.heats import UnknownHeat, UnknownIngot

from tests.fixtures import sample_heats, sample_shipment


class DocumentDeskTest(unittest.TestCase):
    def setUp(self):
        self.heats = sample_heats()
        self.foundry = Foundry(self.heats)
        self.desk = DocumentDesk(self.foundry)
        self.shipment = sample_shipment(self.heats)

    def test_heat_summary(self):
        self.assertEqual(
            self.desk.heat_summary("H1001"),
            [
                "HEAT H1001 AA6061",
                "INGOTS 25",
                "STAMP %s" % assay.short_stamp(self.heats[0]),
            ],
        )

    def test_dispatch_note(self):
        note = self.desk.dispatch_note(self.shipment)
        self.assertEqual(note[0], "DISPATCH SH-8842 TO Kettering Extrusions")
        self.assertEqual(len(note), 6)
        self.assertTrue(note[-1].endswith("KG"))

    def test_trace_ingot(self):
        trace = self.desk.trace_ingot("H1003", "H1003-004")
        self.assertEqual(trace[0], "INGOT H1003-004")
        self.assertIn(assay.short_stamp(self.heats[2]), trace[1])

    def test_trace_unknown_ingot(self):
        with self.assertRaises(UnknownIngot):
            self.desk.trace_ingot("H1003", "H1003-999")

    def test_recall_notice(self):
        notice = self.desk.recall_notice("H1004", "porosity")
        self.assertEqual(notice[1], "REASON porosity")

    def test_unknown_heat(self):
        with self.assertRaises(UnknownHeat):
            self.desk.heat_summary("H9999")


if __name__ == "__main__":
    unittest.main()
