"""A ringing station: the observatory's own view of its records."""

from .link import Consignment
from .schemes import check_entry


class Station:
    """One ringing station, bound to a registry link."""

    def __init__(self, code, link, warden="unassigned"):
        self.code = code
        self.link = link
        self.warden = warden

    def __repr__(self):
        return "Station(%r, warden=%r)" % (self.code, self.warden)

    def record_encounter(self, entry):
        """File the encounter *entry* and return its receipt."""
        checked = check_entry(entry)
        receipts = self.link.submit(Consignment(self.code, [checked]))
        return receipts[0]

    def record_many(self, entries):
        """File *entries* and return their receipts in the same order."""
        checked = [check_entry(entry) for entry in entries]
        receipts = []
        ceiling = self.link.MAX_ENTRIES
        for start in range(0, len(checked), ceiling):
            receipts.extend(
                self.link.submit(
                    Consignment(self.code, checked[start:start + ceiling])))
        return receipts

    def retrieve(self, reference):
        """Return the record the registry holds under *reference*."""
        return self.link.lookup(reference)
