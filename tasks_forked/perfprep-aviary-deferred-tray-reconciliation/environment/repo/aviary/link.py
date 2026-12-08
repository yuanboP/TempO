"""The link out to the national ringing registry."""


class LinkError(RuntimeError):
    """Raised when the registry will not take a consignment."""


class Consignment:
    """A station's entries wrapped up for lodging."""

    def __init__(self, station_code, entries):
        self.station_code = station_code
        self.entries = [dict(entry) for entry in entries]

    def __len__(self):
        return len(self.entries)

    def __repr__(self):
        return "Consignment(%r, %d entries)" % (self.station_code,
                                                len(self.entries))

    def payload(self):
        return {
            "station": self.station_code,
            "entries": [dict(entry) for entry in self.entries],
        }


class RegistryLink:
    """Lodges consignments with the registry and hands back receipts."""

    MAX_ENTRIES = 250

    def __init__(self, endpoint="registry.bto.invalid"):
        self.endpoint = endpoint
        self.lodged = {}
        self._serial = 0

    def __repr__(self):
        return "RegistryLink(%r)" % (self.endpoint,)

    def submit(self, consignment):
        """Lodge *consignment* and return one receipt per entry."""
        if not isinstance(consignment, Consignment):
            raise LinkError("expected a Consignment")
        if len(consignment) > self.MAX_ENTRIES:
            raise LinkError(
                "consignment of %d entries exceeds the registry ceiling of %d"
                % (len(consignment), self.MAX_ENTRIES))

        receipts = []
        for entry in consignment.entries:
            self._serial += 1
            reference = "%s/%05d" % (consignment.station_code, self._serial)
            self.lodged[reference] = dict(entry)
            receipts.append({
                "ring": entry["ring"],
                "reference": reference,
                "state": "lodged",
            })
        return receipts

    def lookup(self, reference):
        """Return the entry stored under *reference*, or ``None``."""
        stored = self.lodged.get(reference)
        return dict(stored) if stored is not None else None
