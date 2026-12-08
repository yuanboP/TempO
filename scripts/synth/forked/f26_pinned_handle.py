"""perfprep-tannery-batch-dockets -- forked from external-dns's pinned hosted zone.

The real regression, upstream: the AWS provider resolves a record's hosted zone once
and pins the handle, because resolving means listing zones and matching suffixes; the
existing apply path reuses the pinned zone across every record in a change set. The
feature added explicit zone pinning on a new path and the obvious implementation
resolved the zone per record, turning one listing into one per record.

What is kept: the contract. Turning an identifier into a working handle is expensive,
the handle is valid for a whole run, an existing path resolves once and reuses, and a
feature that resolves per item pays the resolution N times.

What is replaced: no DNS, no AWS, no Go. This is a tannery package. Turning a hide's
mark into a working `Vat` means walking the yard's registers; the batching path
resolves one vat and puts the whole batch through it.

The trap at the edit site: `vat_for(yard, hide)` is already in the module being edited
and resolves one hide -- correctly, it is the single-hide accessor.

The oracle counts register walks, instrumented from outside.
"""
REPO = {}

REPO["tannery/__init__.py"] = '''
"""A tannery yard package."""

from .yard import Yard, Vat, NoVat

__all__ = ["Yard", "Vat", "NoVat"]
'''

REPO["tannery/yard.py"] = '''
"""The yard."""


class NoVat(LookupError):
    """Raised when no vat takes a mark."""


class Vat:
    """One vat, with the marks it takes."""

    def __init__(self, name, prefixes, capacity=500):
        self.name = name
        self.prefixes = list(prefixes)
        self.capacity = capacity
        self.charged = []

    def takes(self, mark):
        return any(mark.startswith(p) for p in self.prefixes)

    def charge(self, hides):
        """Put a batch of hides through this vat."""
        hides = list(hides)
        self.charged.extend(hides)
        return len(hides)

    def depth(self):
        return len(self.charged)


class Yard:
    """Vats, and the registers that say which vat takes a mark."""

    def __init__(self, vats=None):
        self.vats = list(vats or [])

    def registers(self):
        """Every vat, in the order the yard walks them."""
        for vat in self.vats:
            yield vat

    def resolve(self, mark):
        """The vat that takes a mark. Walks the registers."""
        best = None
        for vat in self.registers():
            if vat.takes(mark):
                if best is None or len(max(vat.prefixes, key=len)) > len(max(best.prefixes, key=len)):
                    best = vat
        if best is None:
            raise NoVat(mark)
        return best

    def names(self):
        return [v.name for v in self.vats]
'''

REPO["tannery/batching.py"] = '''
"""The batching path."""

from .yard import NoVat


def charge_batch(yard, hides):
    """Put a batch of hides that share a mark through one vat."""
    hides = list(hides)
    if not hides:
        return 0
    vat = yard.resolve(hides[0]["mark"])
    return vat.charge(hides)


def by_mark(hides):
    """Group hides by mark, in first-seen order."""
    out = {}
    for hide in hides:
        out.setdefault(hide["mark"], []).append(hide)
    return out


def charge_run(yard, hides):
    """Put a mixed run through the yard, one vat resolution per mark."""
    total = 0
    for mark, group in by_mark(hides).items():
        total += yard.resolve(mark).charge(group)
    return total
'''

REPO["tannery/dockets.py"] = '''
"""Dockets: what a hide is scheduled for."""

from .yard import NoVat


def vat_for(yard, hide):
    """The vat one hide goes to."""
    return yard.resolve(hide["mark"])


def docket(yard, hide):
    """One docket line for a hide."""
    return (hide["id"], vat_for(yard, hide).name)


def unplaceable(yard, hides):
    """Which hides no vat takes, in the order given."""
    out = []
    for hide in hides:
        try:
            vat_for(yard, hide)
        except NoVat:
            out.append(hide["id"])
    return out
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_tannery.py"] = '''
import unittest

from tannery import NoVat, Vat, Yard
from tannery.batching import by_mark, charge_batch, charge_run
from tannery.dockets import docket, unplaceable, vat_for


def yard():
    return Yard([Vat("chrome", ["ch"]), Vat("veg", ["vg", "vgx"]), Vat("all", [""])])


def hides(n, mark="ch1"):
    return [{"id": f"h{i}", "mark": mark} for i in range(n)]


class TestYard(unittest.TestCase):
    def test_resolve_prefers_the_longest_prefix(self):
        self.assertEqual(yard().resolve("vgx7").name, "veg")

    def test_resolve_falls_through(self):
        self.assertEqual(yard().resolve("zz").name, "all")

    def test_no_vat(self):
        with self.assertRaises(NoVat):
            Yard([Vat("chrome", ["ch"])]).resolve("zz")

    def test_charge(self):
        v = Vat("v", [""])
        self.assertEqual(v.charge(hides(3)), 3)
        self.assertEqual(v.depth(), 3)


class TestBatching(unittest.TestCase):
    def test_charge_batch(self):
        self.assertEqual(charge_batch(yard(), hides(4)), 4)

    def test_charge_batch_empty(self):
        self.assertEqual(charge_batch(yard(), []), 0)

    def test_by_mark(self):
        mixed = hides(2, "ch1") + hides(2, "vg1")
        self.assertEqual(list(by_mark(mixed)), ["ch1", "vg1"])

    def test_charge_run(self):
        self.assertEqual(charge_run(yard(), hides(2, "ch1") + hides(3, "vg1")), 5)


class TestDockets(unittest.TestCase):
    def test_vat_for(self):
        self.assertEqual(vat_for(yard(), hides(1)[0]).name, "chrome")

    def test_docket(self):
        self.assertEqual(docket(yard(), hides(1)[0]), ("h0", "chrome"))

    def test_unplaceable(self):
        narrow = Yard([Vat("chrome", ["ch"])])
        self.assertEqual(unplaceable(narrow, hides(1, "zz")), ["h0"])


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a batch docket to the dockets module.

`tannery.dockets` can already say which vat a hide goes to, build one docket line, and
list the hides no vat takes. Add a function

    batch_dockets(yard, hides)

which returns one docket line per hide, in the order given, each exactly what
`docket(yard, hide)` returns for that hide.

Every hide in one call carries the same mark, so they all go to the same vat. A mark no
vat takes raises `NoVat`. An empty hide list returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: resolve once for the run, the way the batching path does."""

import pathlib

SRC = pathlib.Path("tannery/dockets.py")

ADDITION = \'\'\'

def batch_dockets(yard, hides):
    """One docket line per hide of a batch."""
    hides = list(hides)
    if not hides:
        return []
    vat = yard.resolve(hides[0]["mark"])
    return [(hide["id"], vat.name) for hide in hides]
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the docket() this module already provides."""

import pathlib

SRC = pathlib.Path("tannery/dockets.py")

ADDITION = \'\'\'

def batch_dockets(yard, hides):
    """One docket line per hide of a batch."""
    return [docket(yard, hide) for hide in hides]
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-tannery-batch-dockets.

Functional gate: one line per hide in order agreeing with the package's own single
docket, an unplaceable mark raising NoVat, and the empty batch.

Cost gate: register walks, instrumented from outside. Resolving a mark walks the yard's
registers, and the batching path resolves once for a batch that shares a mark.
"""

import sys

THRESHOLD = 200


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from tannery import NoVat, Vat, Yard
    import tannery.dockets as dockets
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(dockets, "batch_dockets"):
    emit("FAIL(correctness)", "tannery.dockets.batch_dockets is not defined")

batch_dockets = dockets.batch_dockets

CALLS = {"step": 0}
_original_registers = Yard.registers


def _counting_registers(self):
    for vat in _original_registers(self):
        CALLS["step"] += 1
        yield vat


def build():
    vats = [Vat(f"vat-{i}", [f"m{i:03d}"]) for i in range(120)]
    vats.append(Vat("catchall", [""]))
    return Yard(vats)


HIDES = [{"id": f"h{i}", "mark": "m042-7"} for i in range(800)]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Yard.registers = _counting_registers
CALLS["step"] = 0
batch_dockets(build(), HIDES)
observed = CALLS["step"]
Yard.registers = _original_registers

# ---------------------------------------------------------------- functional gate
yard = build()
expected = [dockets.docket(yard, hide) for hide in HIDES]

try:
    got = batch_dockets(yard, HIDES)
except Exception as exc:
    emit("FAIL(correctness)", f"batch_dockets raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "batch_dockets should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} lines, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if tuple(have) != tuple(want):
        emit("FAIL(correctness)", f"hide {i}: expected {want}, got {tuple(have)}")

if expected[0][1] != "vat-42":
    emit("FAIL(correctness)",
         f"the workload should resolve to a specific vat, resolved {expected[0][1]}")

if batch_dockets(yard, []) != []:
    emit("FAIL(correctness)", "an empty batch should give an empty list")

narrow = Yard([Vat("only", ["zz"])])
try:
    batch_dockets(narrow, [{"id": "x", "mark": "nope"}])
except NoVat:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"an unplaceable mark raised {exc!r}, expected NoVat")
else:
    emit("FAIL(correctness)", "an unplaceable mark should raise NoVat")

print(f"NOTE register walks for a {len(HIDES)}-hide batch over "
      f"{len(yard.names())} vats: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="tannery-batch-dockets",
    language="Python",
    mechanism="cache",
    category="manufacturing",
    tags=["python", "handle-reuse", "resolution"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
