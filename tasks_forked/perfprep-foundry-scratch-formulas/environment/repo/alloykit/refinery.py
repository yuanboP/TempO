"""The refinery: the object the pour room actually talks to."""

import hashlib

from .compiler import FormulaError, compile_source
from .store import FormulaStore


class Refinery:
    """Serves charge programs for the formulas on a :class:`FormulaStore`.

    Every program the refinery hands out is filed under a key describing where
    it came from -- the stored name and its revision stamp, a name plus a
    temper override, a digest of a blend, and so on.
    """

    def __init__(self, store=None):
        self.store = store if store is not None else FormulaStore()
        self._programs = {}

    def __repr__(self):
        return "<Refinery %d formulas, %d programs>" % (
            len(self.store),
            len(self._programs),
        )

    # -- the shelf -----------------------------------------------------

    def _program(self, key, text, origin):
        program = self._programs.get(key)
        if program is None:
            program = compile_source(text, origin)
            self._programs[key] = program
        return program

    def shelved(self):
        """Names of stored formulas that have a program on the shelf."""
        return sorted({key[1] for key in self._programs if key[0] == "stored"})

    def purge(self):
        """Drop every program on the shelf."""
        self._programs.clear()

    # -- stored formulas -----------------------------------------------

    def program(self, name):
        """Program for the stored formula ``name``."""
        text, stamp = self.store.read(name)
        return self._program(("stored", name, stamp), text, name)

    def charge(self, name, tonnage):
        """Element -> kilograms for a heat of the stored formula ``name``."""
        return self.program(name).charge(tonnage)

    def retempered(self, name, temper):
        """Program for stored formula ``name`` with its temper overridden."""
        text, stamp = self.store.read(name)
        amended = text.rstrip("\n") + "\ntemper %g\n" % float(temper)
        return self._program(("tempered", name, stamp, float(temper)), amended, name)

    def blended(self, first, second):
        """Program for the two stored formulas poured together, part for part."""
        left, _ = self.store.read(first)
        right, _ = self.store.read(second)
        spliced = _splice(left, right, "%s+%s" % (first, second))
        mark = hashlib.sha1(spliced.encode("utf-8")).hexdigest()[:12]
        return self._program(("blend", mark, None), spliced, first)

    def tramp_report(self, names):
        """Name -> tramp load for each stored formula in ``names``."""
        report = {}
        for name in names:
            report[name] = self.program(name).tramp
        return report


def _splice(left, right, name):
    """Merge two formula sources into one, dropping the second's alloy line."""
    lines = ["alloy %s" % name]
    for text in (left, right):
        for raw in text.splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or line.startswith("alloy "):
                continue
            lines.append(line)
    if len(lines) == 1:
        raise FormulaError("nothing to splice into %s" % name)
    return "\n".join(lines) + "\n"
