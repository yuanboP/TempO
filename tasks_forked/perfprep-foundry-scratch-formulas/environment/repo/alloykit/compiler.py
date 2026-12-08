"""Read formula source and turn it into a charge program.

Formula source is line oriented.  A blank line or a line starting with ``#`` is
ignored; everything else is a directive::

    alloy bell-bronze
    part copper 78
    part tin 21
    part zinc 1
    ceiling lead 0.004
    temper 1180
    note cast in dry sand
"""

from . import solver

DIRECTIVES = ("alloy", "part", "ceiling", "temper", "note")


class FormulaError(ValueError):
    """Formula source is malformed."""


class ChargeProgram:
    """A settled formula, ready to be scaled to any heat size."""

    def __init__(self, name, fractions, ceilings, temper, notes, origin):
        self.name = name
        self.fractions = dict(fractions)
        self.ceilings = dict(ceilings)
        self.temper = temper
        self.notes = tuple(notes)
        self.origin = origin

    def __repr__(self):
        return "<ChargeProgram %s from %s>" % (self.name, self.origin)

    @property
    def elements(self):
        return tuple(sorted(self.fractions))

    @property
    def tramp(self):
        return solver.tramp_load(self.fractions, self.ceilings)

    def charge(self, tonnage):
        """Element -> kilograms for a heat of ``tonnage`` tonnes."""
        tonnage = float(tonnage)
        if tonnage <= 0.0:
            raise FormulaError("tonnage must be positive")
        kilos = {}
        for element in sorted(self.fractions):
            kilos[element] = round(self.fractions[element] * tonnage * 1000.0, 6)
        return kilos

    def holds(self, element, fraction):
        """True if adding ``fraction`` of ``element`` stays under its ceiling."""
        ceiling = self.ceilings.get(element)
        if ceiling is None:
            return True
        return self.fractions.get(element, 0.0) + float(fraction) <= float(ceiling)


def _number(word, directive):
    try:
        return float(word)
    except ValueError:
        raise FormulaError("%s expects a number, got %r" % (directive, word))


def parse_source(text):
    """Return the plain spec dict described by ``text``."""
    spec = {"name": None, "parts": [], "ceilings": {}, "temper": None, "notes": []}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        words = line.split()
        head = words[0]
        if head not in DIRECTIVES:
            raise FormulaError("line %d: unknown directive %r" % (lineno, head))
        if head == "alloy":
            if len(words) != 2:
                raise FormulaError("line %d: alloy takes one name" % lineno)
            spec["name"] = words[1]
        elif head == "part":
            if len(words) != 3:
                raise FormulaError("line %d: part takes element and weight" % lineno)
            spec["parts"].append((words[1], _number(words[2], "part")))
        elif head == "ceiling":
            if len(words) != 3:
                raise FormulaError("line %d: ceiling takes element and fraction" % lineno)
            spec["ceilings"][words[1]] = _number(words[2], "ceiling")
        elif head == "temper":
            if len(words) != 2:
                raise FormulaError("line %d: temper takes one number" % lineno)
            spec["temper"] = _number(words[1], "temper")
        else:
            spec["notes"].append(" ".join(words[1:]))
    if spec["name"] is None:
        raise FormulaError("formula never names an alloy")
    if not spec["parts"]:
        raise FormulaError("formula %s lists no parts" % spec["name"])
    return spec


def compile_source(text, origin="<inline>"):
    """Compile formula ``text`` into a :class:`ChargeProgram`."""
    spec = parse_source(text)
    try:
        fractions = solver.solve_charge(spec["parts"], spec["ceilings"])
    except solver.BalanceError as exc:
        raise FormulaError("%s: %s" % (spec["name"], exc))
    return ChargeProgram(
        spec["name"],
        fractions,
        spec["ceilings"],
        spec["temper"],
        spec["notes"],
        origin,
    )
