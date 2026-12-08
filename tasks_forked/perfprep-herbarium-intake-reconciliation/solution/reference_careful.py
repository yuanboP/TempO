"""Apply the efficient reference implementation."""

import io
import os

PATH = os.path.join("herbarium", "intake.py")

ADDITION = '''

class ReconcileReport:
    """What a curator learns about an arriving batch."""

    def __init__(self, duplicates=None, accepted=None):
        self.duplicates = list(duplicates or [])
        self.accepted = list(accepted or [])

    def __repr__(self):
        return "ReconcileReport(duplicates=%r, accepted=%r)" % (self.duplicates, self.accepted)


def reconcile(shelved, arriving):
    """Split an arriving batch into what is already held and what is not."""
    shelved = list(shelved)
    arriving = list(arriving)
    table = KeyTable(shelved + arriving)

    held = {}
    for sheet in shelved:
        key = table.key_for(sheet)
        if key not in held:
            held[key] = sheet.accession

    report = ReconcileReport()
    for sheet in arriving:
        matched = held.get(table.key_for(sheet))
        if matched is None:
            report.accepted.append(sheet)
        else:
            report.duplicates.append((sheet, matched))
    return report
'''

with io.open(PATH, "r", encoding="utf-8") as handle:
    source = handle.read()

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\n") + "\n" + ADDITION)

print("applied careful reference to " + PATH)
