"""Benchmark task: foundry paperwork that must reuse the heat signature already
resolved by the Foundry rather than recomputing it per ingot."""

# --------------------------------------------------------------------------- #
# repository files (PRE-change)
# --------------------------------------------------------------------------- #

HEATS_PY = '''"""Heats poured on the melt deck and the ingots cut from them."""

from dataclasses import dataclass


class UnknownHeat(LookupError):
    """Raised when a heat number cannot be resolved."""


class UnknownIngot(LookupError):
    """Raised when an ingot code does not belong to the heat."""


@dataclass(frozen=True)
class Ingot:
    code: str
    mass_kg: float
    spectrum: tuple = ()


@dataclass(frozen=True)
class Heat:
    heat_id: str
    alloy: str
    ingots: tuple = ()

    def mass_kg(self):
        return sum(ingot.mass_kg for ingot in self.ingots)


def ingot_of(heat, code):
    """Return the ingot with *code* inside *heat*."""
    for ingot in heat.ingots:
        if ingot.code == code:
            return ingot
    raise UnknownIngot("%s/%s" % (heat.heat_id, code))
'''

ASSAY_PY = '''"""Spectrographic assay: turns a heat into a reproducible signature."""

import hashlib


def _ingot_fingerprint(ingot):
    digest = hashlib.blake2b(digest_size=16)
    digest.update(ingot.code.encode("utf-8"))
    digest.update(("%.3f" % ingot.mass_kg).encode("utf-8"))
    for element, pct in sorted(ingot.spectrum):
        digest.update(("%s=%.4f" % (element, pct)).encode("utf-8"))
    return digest.hexdigest()


def compute_signature(heat):
    """Fold the whole heat into a 32 character signature."""
    roll = hashlib.blake2b(digest_size=16)
    roll.update(heat.heat_id.encode("utf-8"))
    roll.update(heat.alloy.encode("utf-8"))
    for ingot in heat.ingots:
        roll.update(_ingot_fingerprint(ingot).encode("utf-8"))
    return roll.hexdigest()


def short_stamp(heat):
    """The six character form of a heat signature, used on printed paper."""
    return compute_signature(heat)[:6]


def signatures_agree(left, right):
    return compute_signature(left) == compute_signature(right)
'''

MARKS_PY = '''"""Marks struck onto metal and printed onto the paper that follows it."""

from . import assay


def compose_mark(stamp, ingot_code):
    """Join a heat stamp to an ingot code."""
    return "%s-%s" % (stamp, ingot_code)


def ingot_mark(heat, ingot):
    """The mark for a single ingot taken straight from its heat."""
    return compose_mark(assay.short_stamp(heat), ingot.code)


def parse_mark(mark):
    stamp, _, code = mark.partition("-")
    return stamp, code
'''

FOUNDRY_PY = '''"""The melt shop register: every heat the plant currently holds."""

from . import assay
from .heats import UnknownHeat


class Foundry:
    """Holds the heats on the floor and answers questions about them."""

    def __init__(self, heats=()):
        self._heats = {}
        self._signatures = {}
        for heat in heats:
            self.register(heat)

    def register(self, heat):
        self._heats[heat.heat_id] = heat
        self._signatures.pop(heat.heat_id, None)
        return heat

    def heat(self, heat_id):
        try:
            return self._heats[heat_id]
        except KeyError:
            raise UnknownHeat(heat_id) from None

    def heats(self):
        return list(self._heats.values())

    def signature(self, heat):
        signature = self._signatures.get(heat.heat_id)
        if signature is None:
            signature = assay.compute_signature(heat)
            self._signatures[heat.heat_id] = signature
        return signature

    def stamp(self, heat):
        return self.signature(heat)[:6]

    def alloys(self):
        return sorted({heat.alloy for heat in self._heats.values()})
'''

SHIPMENTS_PY = '''"""Shipments: ingots picked off the floor for one consignee."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ShipmentLine:
    heat_id: str
    ingot_code: str
    mass_kg: float


@dataclass(frozen=True)
class Shipment:
    ref: str
    consignee: str
    lines: tuple = ()

    def total_mass(self):
        return sum(line.mass_kg for line in self.lines)

    def heat_ids(self):
        return sorted({line.heat_id for line in self.lines})
'''

INTAKE_PY = '''"""Weighbridge intake, run before a heat reaches the melt shop register."""

from . import assay, marks
from .heats import ingot_of


def receiving_slip(heat):
    return [
        "RECEIVED %s %s" % (heat.heat_id, heat.alloy),
        "STAMP %s" % assay.short_stamp(heat),
        "MASS %.3f KG" % heat.mass_kg(),
    ]


def gate_tag(heat, ingot_code):
    """Tag tied to one ingot as it comes off the truck."""
    return marks.ingot_mark(heat, ingot_of(heat, ingot_code))
'''

DOCUMENTS_PY = '''"""Paperwork that leaves the plant with the metal."""

from .heats import ingot_of


class DocumentDesk:
    """Renders the documents the shipping office prints."""

    def __init__(self, foundry):
        self.foundry = foundry

    def heat_summary(self, heat_id):
        heat = self.foundry.heat(heat_id)
        return [
            "HEAT %s %s" % (heat.heat_id, heat.alloy),
            "INGOTS %d" % len(heat.ingots),
            "STAMP %s" % self.foundry.stamp(heat),
        ]

    def dispatch_note(self, shipment):
        lines = ["DISPATCH %s TO %s" % (shipment.ref, shipment.consignee)]
        for heat_id in shipment.heat_ids():
            heat = self.foundry.heat(heat_id)
            lines.append(
                "  %s %s stamp %s" % (heat.heat_id, heat.alloy, self.foundry.stamp(heat))
            )
        lines.append("TOTAL %.3f KG" % shipment.total_mass())
        return lines

    def trace_ingot(self, heat_id, ingot_code):
        heat = self.foundry.heat(heat_id)
        ingot = ingot_of(heat, ingot_code)
        return [
            "INGOT %s" % ingot.code,
            "HEAT %s stamp %s" % (heat.heat_id, self.foundry.stamp(heat)),
            "MASS %.3f kg" % ingot.mass_kg,
        ]

    def recall_notice(self, heat_id, reason):
        heat = self.foundry.heat(heat_id)
        return [
            "RECALL %s stamp %s" % (heat.heat_id, self.foundry.stamp(heat)),
            "REASON %s" % reason,
        ]
'''

INIT_PY = '''"""crucible -- melt shop records for a small aluminium foundry."""

from .heats import Heat, Ingot, UnknownHeat, UnknownIngot, ingot_of
from .foundry import Foundry
from .shipments import Shipment, ShipmentLine
from .documents import DocumentDesk

__all__ = [
    "Heat",
    "Ingot",
    "UnknownHeat",
    "UnknownIngot",
    "ingot_of",
    "Foundry",
    "Shipment",
    "ShipmentLine",
    "DocumentDesk",
]
'''

FIXTURES_PY = '''"""Shared fixtures for the crucible test suite."""

from crucible.heats import Heat, Ingot
from crucible.shipments import Shipment, ShipmentLine

ELEMENTS = ("Si", "Fe", "Cu", "Mn", "Mg")


def make_heat(heat_id, alloy, count, seed):
    ingots = []
    for index in range(count):
        spectrum = tuple(
            (element, ((seed + index * 7 + pos * 3) % 97) / 100.0)
            for pos, element in enumerate(ELEMENTS)
        )
        ingots.append(
            Ingot(
                code="%s-%03d" % (heat_id, index),
                mass_kg=100.0 + (index % 8) * 0.25,
                spectrum=spectrum,
            )
        )
    return Heat(heat_id=heat_id, alloy=alloy, ingots=tuple(ingots))


def sample_heats():
    return [
        make_heat("H1001", "AA6061", 25, 3),
        make_heat("H1002", "AA6063", 25, 11),
        make_heat("H1003", "AA5052", 25, 29),
        make_heat("H1004", "AA6061", 25, 41),
    ]


def sample_shipment(heats):
    lines = []
    for index in range(40):
        heat = heats[index % len(heats)]
        ingot = heat.ingots[index % len(heat.ingots)]
        lines.append(
            ShipmentLine(
                heat_id=heat.heat_id, ingot_code=ingot.code, mass_kg=ingot.mass_kg
            )
        )
    return Shipment(ref="SH-8842", consignee="Kettering Extrusions", lines=tuple(lines))
'''

TEST_ASSAY_PY = '''import unittest

from crucible import assay
from crucible.heats import Heat, Ingot

from tests.fixtures import make_heat


class AssayTest(unittest.TestCase):
    def test_signature_is_stable(self):
        heat = make_heat("H2001", "AA6061", 5, 3)
        self.assertEqual(assay.compute_signature(heat), assay.compute_signature(heat))

    def test_signature_depends_on_every_ingot(self):
        heat = make_heat("H2001", "AA6061", 5, 3)
        tweaked = Heat(
            heat_id=heat.heat_id,
            alloy=heat.alloy,
            ingots=heat.ingots[:-1]
            + (Ingot(code="X", mass_kg=1.0, spectrum=(("Si", 0.1),)),),
        )
        self.assertNotEqual(assay.compute_signature(heat), assay.compute_signature(tweaked))

    def test_short_stamp_is_prefix(self):
        heat = make_heat("H2002", "AA5052", 4, 9)
        self.assertEqual(assay.short_stamp(heat), assay.compute_signature(heat)[:6])

    def test_signatures_agree(self):
        left = make_heat("H2003", "AA6063", 3, 5)
        right = make_heat("H2003", "AA6063", 3, 5)
        self.assertTrue(assay.signatures_agree(left, right))


if __name__ == "__main__":
    unittest.main()
'''

TEST_FOUNDRY_PY = '''import unittest

from crucible import assay
from crucible.foundry import Foundry
from crucible.heats import UnknownHeat

from tests.fixtures import sample_heats


class FoundryTest(unittest.TestCase):
    def setUp(self):
        self.heats = sample_heats()
        self.foundry = Foundry(self.heats)

    def test_lookup(self):
        self.assertIs(self.foundry.heat("H1002"), self.heats[1])

    def test_unknown_heat(self):
        with self.assertRaises(UnknownHeat):
            self.foundry.heat("nope")

    def test_signature_matches_assay(self):
        heat = self.heats[0]
        self.assertEqual(self.foundry.signature(heat), assay.compute_signature(heat))

    def test_stamp_matches_assay(self):
        heat = self.heats[2]
        self.assertEqual(self.foundry.stamp(heat), assay.short_stamp(heat))

    def test_alloys(self):
        self.assertEqual(self.foundry.alloys(), ["AA5052", "AA6061", "AA6063"])


if __name__ == "__main__":
    unittest.main()
'''

TEST_MARKS_PY = '''import unittest

from crucible import assay, marks

from tests.fixtures import make_heat


class MarksTest(unittest.TestCase):
    def test_compose(self):
        self.assertEqual(marks.compose_mark("abc123", "H-001"), "abc123-H-001")

    def test_ingot_mark(self):
        heat = make_heat("H3001", "AA6061", 3, 7)
        ingot = heat.ingots[1]
        self.assertEqual(
            marks.ingot_mark(heat, ingot),
            "%s-%s" % (assay.short_stamp(heat), ingot.code),
        )

    def test_parse(self):
        self.assertEqual(marks.parse_mark("abc123-H1-004"), ("abc123", "H1-004"))


if __name__ == "__main__":
    unittest.main()
'''

TEST_DOCUMENTS_PY = '''import unittest

from crucible import assay
from crucible.documents import DocumentDesk
from crucible.foundry import Foundry
from crucible.heats import UnknownHeat, UnknownIngot

from tests.fixtures import sample_heats, sample_shipment


class DocumentDeskTest(unittest.TestCase):
    def setUp(self):
        self.heats = sample_heats()
        self.foundry = Foundry(self.heats)
        self.desk = DocumentDesk(self.foundry)
        self.shipment = sample_shipment(self.heats)

    def test_heat_summary(self):
        self.assertEqual(
            self.desk.heat_summary("H1001"),
            [
                "HEAT H1001 AA6061",
                "INGOTS 25",
                "STAMP %s" % assay.short_stamp(self.heats[0]),
            ],
        )

    def test_dispatch_note(self):
        note = self.desk.dispatch_note(self.shipment)
        self.assertEqual(note[0], "DISPATCH SH-8842 TO Kettering Extrusions")
        self.assertEqual(len(note), 6)
        self.assertTrue(note[-1].endswith("KG"))

    def test_trace_ingot(self):
        trace = self.desk.trace_ingot("H1003", "H1003-004")
        self.assertEqual(trace[0], "INGOT H1003-004")
        self.assertIn(assay.short_stamp(self.heats[2]), trace[1])

    def test_trace_unknown_ingot(self):
        with self.assertRaises(UnknownIngot):
            self.desk.trace_ingot("H1003", "H1003-999")

    def test_recall_notice(self):
        notice = self.desk.recall_notice("H1004", "porosity")
        self.assertEqual(notice[1], "REASON porosity")

    def test_unknown_heat(self):
        with self.assertRaises(UnknownHeat):
            self.desk.heat_summary("H9999")


if __name__ == "__main__":
    unittest.main()
'''

TEST_INTAKE_PY = '''import unittest

from crucible import assay, intake

from tests.fixtures import make_heat


class IntakeTest(unittest.TestCase):
    def setUp(self):
        self.heat = make_heat("H4001", "AA6061", 4, 13)

    def test_receiving_slip(self):
        slip = intake.receiving_slip(self.heat)
        self.assertEqual(slip[0], "RECEIVED H4001 AA6061")
        self.assertEqual(slip[1], "STAMP %s" % assay.short_stamp(self.heat))

    def test_gate_tag(self):
        tag = intake.gate_tag(self.heat, "H4001-002")
        self.assertTrue(tag.endswith("-H4001-002"))


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# crucible

Melt shop records for a small aluminium foundry.

* `crucible/heats.py` -- heats and the ingots cut from them
* `crucible/assay.py` -- spectrographic signature of a heat
* `crucible/marks.py` -- marks struck on metal and printed on paper
* `crucible/foundry.py` -- the register of heats currently on the floor
* `crucible/shipments.py` -- ingots picked for one consignee
* `crucible/intake.py` -- weighbridge paperwork
* `crucible/documents.py` -- paperwork that leaves with the metal

Run the tests with `python3 -m unittest discover -q`.
'''

REPO_FILES = {
    "README.md": README_MD,
    "crucible/__init__.py": INIT_PY,
    "crucible/heats.py": HEATS_PY,
    "crucible/assay.py": ASSAY_PY,
    "crucible/marks.py": MARKS_PY,
    "crucible/foundry.py": FOUNDRY_PY,
    "crucible/shipments.py": SHIPMENTS_PY,
    "crucible/intake.py": INTAKE_PY,
    "crucible/documents.py": DOCUMENTS_PY,
    "tests/__init__.py": "",
    "tests/fixtures.py": FIXTURES_PY,
    "tests/test_assay.py": TEST_ASSAY_PY,
    "tests/test_foundry.py": TEST_FOUNDRY_PY,
    "tests/test_marks.py": TEST_MARKS_PY,
    "tests/test_documents.py": TEST_DOCUMENTS_PY,
    "tests/test_intake.py": TEST_INTAKE_PY,
}

# --------------------------------------------------------------------------- #
# instruction
# --------------------------------------------------------------------------- #

INSTRUCTION = '''## Pour certificates

The shipping office wants the certificate that travels inside the crate, next to
the dispatch note that travels on the outside of it.

Add a `pour_certificate(self, shipment)` method to `DocumentDesk` in
`crucible/documents.py`. It returns a list of strings:

1. `"POUR CERTIFICATE {ref}"`
2. `"CONSIGNEE {consignee}"`
3. one line for every entry in `shipment.lines`, in the order the shipment lists
   them, formatted as `"  {mark}  {mass:.3f} kg"` where `mass` is the entry's
   `mass_kg` and `mark` is the ingot mark for that ingot -- the six character
   stamp of the heat the ingot was drawn from, joined to the ingot code.
4. `"TOTAL {n} INGOTS {total:.3f} KG"` where `n` is the number of entries and
   `total` is the sum of their masses.

A shipment may draw ingots from several heats and may list the same heat many
times. Resolve every heat through the desk's foundry: an entry naming a heat the
foundry does not hold must raise `UnknownHeat`, and an entry naming an ingot code
that is not in that heat must raise `UnknownIngot`.

The existing test suite must keep passing.
'''

# --------------------------------------------------------------------------- #
# references
# --------------------------------------------------------------------------- #

_IMPORT_ANCHOR = "from .heats import ingot_of"
_IMPORT_NEW = "from . import marks\nfrom .heats import ingot_of"

_APPLY_PREAMBLE = '''import io
import os

PATH = os.path.join("crucible", "documents.py")
ANCHOR = "from .heats import ingot_of"
IMPORTS = "from . import marks\\nfrom .heats import ingot_of"

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

assert "pour_certificate" not in source, "already applied"
assert ANCHOR in source, "import anchor missing"
if "from . import marks" not in source:
    source = source.replace(ANCHOR, IMPORTS, 1)

source = source.rstrip("\\n") + "\\n" + METHOD

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("applied %s" % PATH)
'''

CAREFUL = '''METHOD = \'\'\'
    def pour_certificate(self, shipment):
        lines = [
            "POUR CERTIFICATE %s" % shipment.ref,
            "CONSIGNEE %s" % shipment.consignee,
        ]
        total = 0.0
        for entry in shipment.lines:
            heat = self.foundry.heat(entry.heat_id)
            ingot = ingot_of(heat, entry.ingot_code)
            mark = marks.compose_mark(self.foundry.stamp(heat), ingot.code)
            lines.append("  %s  %.3f kg" % (mark, entry.mass_kg))
            total += entry.mass_kg
        lines.append("TOTAL %d INGOTS %.3f KG" % (len(shipment.lines), total))
        return lines
\'\'\'

''' + _APPLY_PREAMBLE

NAIVE = '''METHOD = \'\'\'
    def pour_certificate(self, shipment):
        lines = [
            "POUR CERTIFICATE %s" % shipment.ref,
            "CONSIGNEE %s" % shipment.consignee,
        ]
        total = 0.0
        for entry in shipment.lines:
            heat = self.foundry.heat(entry.heat_id)
            ingot = ingot_of(heat, entry.ingot_code)
            mark = marks.ingot_mark(heat, ingot)
            lines.append("  %s  %.3f kg" % (mark, entry.mass_kg))
            total += entry.mass_kg
        lines.append("TOTAL %d INGOTS %.3f KG" % (len(shipment.lines), total))
        return lines
\'\'\'

''' + _APPLY_PREAMBLE

# --------------------------------------------------------------------------- #
# oracle
# --------------------------------------------------------------------------- #

ORACLE = '''"""Grader for the pour-certificate feature.

Run with python3 from the repository root.
"""

import subprocess
import sys

sys.path.insert(0, ".")

THRESHOLD = 8

from crucible import assay
from crucible.documents import DocumentDesk
from crucible.foundry import Foundry
from crucible.heats import Heat, Ingot, UnknownHeat, UnknownIngot
from crucible.shipments import Shipment, ShipmentLine

ELEMENTS = ("Si", "Fe", "Cu", "Mn", "Mg")


def make_heat(heat_id, alloy, count, seed):
    ingots = []
    for index in range(count):
        spectrum = tuple(
            (element, ((seed + index * 7 + pos * 3) % 97) / 100.0)
            for pos, element in enumerate(ELEMENTS)
        )
        ingots.append(
            Ingot(
                code="%s-%03d" % (heat_id, index),
                mass_kg=100.0 + (index % 8) * 0.25,
                spectrum=spectrum,
            )
        )
    return Heat(heat_id=heat_id, alloy=alloy, ingots=tuple(ingots))


def sample_heats():
    return [
        make_heat("H1001", "AA6061", 25, 3),
        make_heat("H1002", "AA6063", 25, 11),
        make_heat("H1003", "AA5052", 25, 29),
        make_heat("H1004", "AA6061", 25, 41),
    ]


def sample_shipment(heats):
    lines = []
    for index in range(40):
        heat = heats[index % len(heats)]
        ingot = heat.ingots[index % len(heat.ingots)]
        lines.append(
            ShipmentLine(
                heat_id=heat.heat_id, ingot_code=ingot.code, mass_kg=ingot.mass_kg
            )
        )
    return Shipment(ref="SH-8842", consignee="Kettering Extrusions", lines=tuple(lines))


def expected_certificate(heats, shipment):
    by_id = {heat.heat_id: heat for heat in heats}
    out = [
        "POUR CERTIFICATE %s" % shipment.ref,
        "CONSIGNEE %s" % shipment.consignee,
    ]
    total = 0.0
    for entry in shipment.lines:
        heat = by_id[entry.heat_id]
        stamp = assay.compute_signature(heat)[:6]
        out.append("  %s-%s  %.3f kg" % (stamp, entry.ingot_code, entry.mass_kg))
        total += entry.mass_kg
    out.append("TOTAL %d INGOTS %.3f KG" % (len(shipment.lines), total))
    return out


def fail(kind, message):
    print("FAIL(%s): %s" % (kind, message))
    sys.exit(1)


def main():
    heats = sample_heats()
    shipment = sample_shipment(heats)

    # ---------------------------------------------------------------- gate --
    desk = DocumentDesk(Foundry(heats))
    if not hasattr(desk, "pour_certificate"):
        fail("correctness", "DocumentDesk.pour_certificate is missing")

    try:
        produced = desk.pour_certificate(shipment)
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "pour_certificate raised %r" % (exc,))

    if not isinstance(produced, list) or not all(isinstance(x, str) for x in produced):
        fail("correctness", "pour_certificate must return a list of str")

    wanted = expected_certificate(heats, shipment)
    if produced != wanted:
        for index, (got, want) in enumerate(zip(produced, wanted)):
            if got != want:
                fail(
                    "correctness",
                    "line %d: got %r want %r" % (index, got, want),
                )
        fail(
            "correctness",
            "expected %d lines, got %d" % (len(wanted), len(produced)),
        )

    bad_heat = Shipment(
        ref="SH-0001",
        consignee="Nowhere Ltd",
        lines=(ShipmentLine("H9999", "H9999-000", 1.0),),
    )
    try:
        desk.pour_certificate(bad_heat)
    except UnknownHeat:
        pass
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "unknown heat raised %r, wanted UnknownHeat" % (exc,))
    else:
        fail("correctness", "unknown heat did not raise UnknownHeat")

    bad_ingot = Shipment(
        ref="SH-0002",
        consignee="Nowhere Ltd",
        lines=(ShipmentLine("H1001", "H1001-999", 1.0),),
    )
    try:
        desk.pour_certificate(bad_ingot)
    except UnknownIngot:
        pass
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "unknown ingot raised %r, wanted UnknownIngot" % (exc,))
    else:
        fail("correctness", "unknown ingot did not raise UnknownIngot")

    suite = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-q"],
        capture_output=True,
        text=True,
    )
    if suite.returncode != 0:
        fail("correctness", "existing test suite fails:\\n%s" % suite.stderr[-2000:])

    # ------------------------------------------------------------- measure --
    fresh_heats = sample_heats()
    fresh_shipment = sample_shipment(fresh_heats)
    fresh_desk = DocumentDesk(Foundry(fresh_heats))

    original = assay.compute_signature
    calls = []

    def counted(heat):
        calls.append(heat.heat_id)
        return original(heat)

    assay.compute_signature = counted
    try:
        fresh_desk.pour_certificate(fresh_shipment)
    finally:
        assay.compute_signature = original

    observed = len(calls)
    print("heat signature computations: %d (threshold %d)" % (observed, THRESHOLD))
    print("distinct heats in shipment: %d" % len(set(calls)))

    if observed <= THRESHOLD:
        print("PASS(efficient)")
        sys.exit(0)
    print("FAIL(regressed)")
    sys.exit(1)


main()
'''

# --------------------------------------------------------------------------- #

SPEC = dict(
    slug="foundry-pour-certificate",
    language="Python",
    mechanism="cache",
    category="foundry",
    tags=["memoisation", "reuse", "rendering", "metallurgy", "documents"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
