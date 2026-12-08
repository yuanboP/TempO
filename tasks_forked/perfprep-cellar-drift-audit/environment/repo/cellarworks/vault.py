"""The bonded vault ledger.

Every cask in the cellar has one line in the shelf ledger.  A sweep reads the
whole shelf, because the excise book is written as a flat append-only file and
there is no way to seek to a single line.
"""

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class CaskRecord:
    code: str
    cooperage: str
    fill_year: int
    strength: float
    residue: float
    oak_index: int
    curve: List[float] = field(default_factory=list)


class LedgerError(ValueError):
    pass


def _parse_line(line):
    parts = line.split("|")
    if len(parts) != 7:
        raise LedgerError("malformed shelf line: %r" % (line,))
    code, cooperage, fill_year, strength, residue, oak_index, curve = parts
    code = code.strip()
    if not code:
        raise LedgerError("shelf line with no cask code")
    try:
        record = CaskRecord(
            code=code,
            cooperage=cooperage.strip(),
            fill_year=int(fill_year),
            strength=float(strength),
            residue=float(residue),
            oak_index=int(oak_index),
            curve=[float(v) for v in curve.split(",") if v.strip()],
        )
    except ValueError as exc:
        raise LedgerError("bad field in shelf line %r: %s" % (code, exc))
    return record


class VaultLedger:
    """Flat-file view of everything the cellar holds."""

    def __init__(self, lines):
        self._lines = list(lines)

    def add_line(self, line):
        self._lines.append(line)

    def read_all(self):
        # type: () -> Dict[str, CaskRecord]
        out = {}
        for line in self._lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            record = _parse_line(line)
            out[record.code] = record
        return out

    def line_count(self):
        return len(self._lines)
