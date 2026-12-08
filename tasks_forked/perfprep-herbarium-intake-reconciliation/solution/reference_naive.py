"""Apply the correct-but-costly reference implementation."""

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

    report = ReconcileReport()
    for sheet in arriving:
        matched = None
        for existing in shelved:
            if same_profile(sheet, existing):
                matched = existing.accession
                break
        if matched is None:
            report.accepted.append(sheet)
        else:
            report.duplicates.append((sheet, matched))
    return report
'''

with io.open(PATH, "r", encoding="utf-8") as handle:
    source = handle.read()

if "same_profile" not in source:
    source = source.replace(
        "from .keys import KeyTable",
        "from .keys import KeyTable, same_profile",
        1,
    )

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\n") + "\n" + ADDITION)

print("applied naive reference to " + PATH)
