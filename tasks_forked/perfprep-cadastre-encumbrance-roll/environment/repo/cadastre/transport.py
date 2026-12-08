"""Link to the county register.

The register speaks a request/response protocol: one request carries any number
of parcel codes and comes back with a folio for each of them.
"""


class RegisterError(Exception):
    """Raised when the register cannot answer for a code."""


class RegisterLink:
    """A connection to the county register."""

    def __init__(self, folios, log=None):
        self._folios = dict(folios)
        self.log = log if log is not None else []
        self.requests = 0

    def fetch_many(self, codes):
        """Ask the register for `codes` and return {code: folio}."""
        wanted = list(dict.fromkeys(codes))
        self.requests += 1
        self.log.append(tuple(wanted))
        missing = [c for c in wanted if c not in self._folios]
        if missing:
            raise RegisterError("register has no folio for %s" % ", ".join(sorted(missing)))
        return {code: dict(self._folios[code]) for code in wanted}

    def known_codes(self):
        return sorted(self._folios)
