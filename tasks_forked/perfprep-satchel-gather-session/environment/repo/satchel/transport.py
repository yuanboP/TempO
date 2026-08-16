
"""Talking to the depots."""


class Transport:
    """The wire. One dispatch reaches every depot in the payload."""

    def __init__(self, parcels=None):
        self.parcels = dict(parcels or {})
        self.log = []

    def dispatch(self, codes):
        """Send one request for a list of parcel codes."""
        codes = list(codes)
        self.log.append(codes)
        found = {}
        for code in codes:
            if code in self.parcels:
                found[code] = dict(self.parcels[code])
        return found

    def store(self, code, parcel):
        self.parcels[code] = parcel
        return code
