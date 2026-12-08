"""Checking carrier invoices back against the card they cite."""

from dataclasses import dataclass

from .compiler import price_line


@dataclass
class Finding:
    reference: str
    expected_cents: int
    billed_cents: int

    @property
    def delta_cents(self):
        return self.billed_cents - self.expected_cents


def audit_lines(card, lines):
    """Return a finding for every invoice line that misses the card."""
    ladder = card.compiled()
    findings = []
    for line in lines:
        priced = ladder.with_accessorials(line.codes)
        base, surcharge = price_line(priced, line.zone, line.billable_kg)
        expected = base + surcharge
        if line.billed_cents != expected:
            findings.append(Finding(line.reference, expected, line.billed_cents))
    return findings


def recovery_cents(card, lines):
    """How much the audit says was overbilled."""
    return sum(f.delta_cents for f in audit_lines(card, lines) if f.delta_cents > 0)
