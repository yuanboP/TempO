"""Grade records and the book that holds them."""

from dataclasses import dataclass


@dataclass(frozen=True)
class GradeEntry:
    code: str
    name: str
    liquidus_c: int
    density: float
    family: str


class UnknownGrade(KeyError):
    """Raised when a code is absent from a vendor's book."""


class GradeBook:
    """An immutable view over one vendor's published grades."""

    def __init__(self, vendor, entries):
        self.vendor = vendor
        self.entries = tuple(entries)
        self._by_code = {e.code: e for e in self.entries}

    def entry(self, code):
        try:
            return self._by_code[code]
        except KeyError:
            raise UnknownGrade(code) from None

    def codes(self):
        return tuple(e.code for e in self.entries)

    def family(self, name):
        return tuple(e for e in self.entries if e.family == name)

    def __len__(self):
        return len(self.entries)

    def __repr__(self):
        return "<GradeBook %s n=%d>" % (self.vendor, len(self.entries))


def render(entry):
    """The one-line house form for a grade."""
    return "%s %s - liquidus %dC - %s" % (
        entry.code, entry.name, entry.liquidus_c, entry.family)
