import unittest

from tariffkit.audit import audit_lines, recovery_cents
from tariffkit.quoting import quote_shipments
from tariffkit.shipments import BilledLine, Shipment

from .fixtures import sample_card, sample_lines


class AuditTests(unittest.TestCase):
    def test_correct_line_produces_no_finding(self):
        card = sample_card()
        shipment = Shipment("MV-9000", "D", 210, ("APT",))
        billed = quote_shipments(card, [shipment])[0].total_cents
        line = BilledLine("MV-9000", "D", 210, billed, ("APT",))
        self.assertEqual(audit_lines(card, [line]), [])

    def test_overbilled_line_is_flagged(self):
        findings = audit_lines(sample_card(), sample_lines())
        self.assertEqual([f.reference for f in findings], ["MV-0001", "MV-0002"])

    def test_recovery_only_counts_overbilling(self):
        card = sample_card()
        shipment = Shipment("MV-9001", "A", 40)
        billed = quote_shipments(card, [shipment])[0].total_cents
        over = BilledLine("MV-9001", "A", 40, billed + 250)
        under = BilledLine("MV-9002", "A", 40, billed - 100)
        self.assertEqual(recovery_cents(card, [over, under]), 250)


if __name__ == "__main__":
    unittest.main()
