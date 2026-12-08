"""Client for the national queen registry.

Queen records live on the registry side. A dispatch hands the registry a list
of queen codes and comes back with the rows it holds for them.
"""

from dataclasses import dataclass

from ._ledger import LEDGER


@dataclass(frozen=True)
class QueenRecord:
    code: str
    maternal_line: str
    hatch_year: int
    breeder: str


def dispatch(codes):
    """Hand a list of queen codes to the registry and return its raw rows."""
    rows = {}
    for code in codes:
        raw = LEDGER.get(code)
        if raw is not None:
            rows[code] = dict(raw)
    return rows


class RegistryClient:
    """Reads queen records and keeps what the registry has already said."""

    def __init__(self):
        self._known = {}

    def bulk_load(self, codes):
        """Return ``{code: QueenRecord or None}`` for every code given."""
        missing = [c for c in dict.fromkeys(codes) if c not in self._known]
        if missing:
            rows = dispatch(missing)
            for code in missing:
                raw = rows.get(code)
                self._known[code] = QueenRecord(**raw) if raw else None
        return {code: self._known[code] for code in codes}

    def record(self, code):
        """Return the record for one queen code, or ``None``."""
        return self.bulk_load([code])[code]

    def known_codes(self):
        """Return the codes this client already holds an answer for."""
        return sorted(self._known)
