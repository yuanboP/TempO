"""Benchmark task: foundry / shipment certificate lines.

Forked shape (contract preserved, everything recognisable replaced):
  * an expensive resource that answers for a *set* of keys in one go
    (`AssayBench.run_batch`),
  * a repository whose existing consumers all gather keys first,
  * a blessed single-item helper (`ingot_profile`) that quietly routes
    through the set-shaped call with a set of one,
  * a new feature whose obvious per-item implementation reuses that helper.
"""

# ---------------------------------------------------------------- repo files

INIT_PY = '''"""Shop-floor tooling for the Ravensgate iron yard."""

from .bench import AssayBench
from .heats import Heat, Ingot, IngotProfile
from .tolerances import limits_for, known_grades

__all__ = [
    "AssayBench",
    "Heat",
    "Ingot",
    "IngotProfile",
    "limits_for",
    "known_grades",
]
'''

BENCH_PY = '''"""Access to the optical emission bench in the assay room."""


class BenchIdle(RuntimeError):
    """Raised when the bench is started with nothing in the carousel."""


class AssayBench:
    """Reads coupon compositions off the optical emission bench.

    The carousel is loaded with coupons and the bench is started; the
    readings come back keyed by the sample identifier stamped on each
    coupon. Sample identifiers the assay room has never logged are simply
    absent from the readings.
    """

    def __init__(self, coupons):
        self._coupons = {
            sample_id: dict(composition)
            for sample_id, composition in dict(coupons).items()
        }

    def run_batch(self, sample_ids):
        loaded = list(sample_ids)
        if not loaded:
            raise BenchIdle("the bench cannot be started with an empty carousel")
        readings = {}
        for sample_id in loaded:
            coupon = self._coupons.get(sample_id)
            if coupon is not None:
                readings[sample_id] = dict(coupon)
        return readings

    def logged(self, sample_id):
        return sample_id in self._coupons

    def sample_ids(self):
        return sorted(self._coupons)
'''

ALLOYS_PY = '''"""Composition arithmetic for the heats the yard pours."""


def compositions_for(bench, sample_ids):
    wanted = [sample_id for sample_id in dict.fromkeys(sample_ids) if sample_id]
    if not wanted:
        return {}
    return bench.run_batch(wanted)


def composition_for(bench, sample_id):
    return compositions_for(bench, [sample_id]).get(sample_id)


def dominant_element(composition):
    if not composition:
        return None
    return max(sorted(composition), key=lambda element: composition[element])


def trace_excess(composition, limits):
    over = []
    for element in sorted(composition or {}):
        ceiling = limits.get(element)
        if ceiling is not None and composition[element] > ceiling:
            over.append(element)
    return over


def blend(compositions, weights=None):
    """Average a run of compositions, optionally weighted by tapped mass."""
    rows = list(compositions)
    if not rows:
        return {}
    if weights is None:
        weights = [1.0] * len(rows)
    weights = list(weights)
    if len(weights) != len(rows):
        raise ValueError("one weight per composition, please")
    total = float(sum(weights))
    if total <= 0:
        raise ValueError("tapped mass must be positive")
    mixed = {}
    for composition, weight in zip(rows, weights):
        for element, share in composition.items():
            mixed[element] = mixed.get(element, 0.0) + share * weight
    return {element: value / total for element, value in sorted(mixed.items())}
'''

TOLERANCES_PY = '''"""Trace element ceilings the yard certifies against."""

GRADE_LIMITS = {
    "B240": {"S": 0.045, "P": 0.035, "Cu": 0.30},
    "B310": {"S": 0.030, "P": 0.025, "Cu": 0.20, "Sn": 0.020},
    "C120": {"S": 0.060, "P": 0.050},
    "C155": {"S": 0.050, "P": 0.040, "Cu": 0.35, "Ni": 0.15},
}


def limits_for(grade):
    return dict(GRADE_LIMITS.get(grade, {}))


def known_grades():
    return sorted(GRADE_LIMITS)


def ceiling(grade, element):
    return GRADE_LIMITS.get(grade, {}).get(element)
'''

HEATS_PY = '''"""Heats, the ingots they fill, and the profile of a single ingot."""

from dataclasses import dataclass, field
from typing import Optional, Tuple

from .alloys import composition_for, dominant_element, trace_excess


@dataclass(frozen=True)
class Ingot:
    tag: str
    mould: str
    sample_id: str


@dataclass(frozen=True)
class Heat:
    number: str
    grade: str
    master_sample: str
    ingots: Tuple[Ingot, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class IngotProfile:
    tag: str
    mould: str
    dominant: Optional[str]
    flagged: Tuple[str, ...]


def ingot_profile(bench, ingot, limits):
    composition = composition_for(bench, ingot.sample_id)
    if composition is None:
        return None
    return IngotProfile(
        tag=ingot.tag,
        mould=ingot.mould,
        dominant=dominant_element(composition),
        flagged=tuple(trace_excess(composition, limits)),
    )


def master_profile(bench, heat, limits):
    stand_in = Ingot(tag="master", mould="-", sample_id=heat.master_sample)
    return ingot_profile(bench, stand_in, limits)


def poured_moulds(heat):
    return sorted({ingot.mould for ingot in heat.ingots})


def ingot_by_tag(heat, tag):
    for ingot in heat.ingots:
        if ingot.tag == tag:
            return ingot
    return None
'''

CERTS_PY = '''"""Paperwork the yard hands over with a shipment."""

from .alloys import compositions_for, dominant_element, trace_excess
from .heats import ingot_profile
from .tolerances import limits_for


def out_of_tolerance(bench, heat):
    limits = limits_for(heat.grade)
    readings = compositions_for(bench, [ingot.sample_id for ingot in heat.ingots])
    flagged = []
    for ingot in heat.ingots:
        composition = readings.get(ingot.sample_id)
        if composition is None:
            continue
        if trace_excess(composition, limits):
            flagged.append(ingot.tag)
    return flagged


def mould_dominants(bench, heat):
    readings = compositions_for(bench, [ingot.sample_id for ingot in heat.ingots])
    dominants = {}
    for ingot in heat.ingots:
        composition = readings.get(ingot.sample_id)
        if composition is None:
            continue
        dominants[ingot.mould] = dominant_element(composition)
    return dominants


def shipment_tally(bench, heat):
    readings = compositions_for(bench, [ingot.sample_id for ingot in heat.ingots])
    tally = {}
    for ingot in heat.ingots:
        composition = readings.get(ingot.sample_id)
        if composition is None:
            continue
        element = dominant_element(composition)
        tally[element] = tally.get(element, 0) + 1
    return tally


def reject_slip(bench, heat, ingot):
    profile = ingot_profile(bench, ingot, limits_for(heat.grade))
    if profile is None or not profile.flagged:
        return None
    return "{0}/{1} rejected: {2}".format(
        heat.number, profile.tag, ",".join(profile.flagged)
    )
'''

ROSTER_PY = '''"""Stock heats the yard keeps on file for drill and demonstration."""

from .bench import AssayBench
from .heats import Heat, Ingot

STOCK_COUPONS = {
    "R-101": {"Fe": 97.40, "C": 0.32, "Mn": 0.61, "S": 0.021, "Cu": 0.12},
    "R-102": {"Fe": 96.80, "C": 0.29, "Mn": 0.58, "S": 0.091, "Cu": 0.44},
    "R-103": {"Fe": 98.10, "C": 0.18, "Mn": 0.55, "P": 0.041},
    "R-104": {"Fe": 97.05, "C": 0.35, "Mn": 0.64, "Sn": 0.031},
}

STOCK_HEAT = Heat(
    number="H-4471",
    grade="B240",
    master_sample="R-101",
    ingots=(
        Ingot(tag="A01", mould="M11", sample_id="R-101"),
        Ingot(tag="A02", mould="M12", sample_id="R-102"),
        Ingot(tag="A03", mould="M13", sample_id="R-103"),
        Ingot(tag="A04", mould="M14", sample_id="R-901"),
    ),
)


def stock_bench():
    return AssayBench(STOCK_COUPONS)
'''

TESTS_INIT_PY = ''

TEST_ALLOYS_PY = '''import unittest

from foundry.alloys import (
    blend,
    composition_for,
    compositions_for,
    dominant_element,
    trace_excess,
)
from foundry.bench import AssayBench, BenchIdle

COUPONS = {
    "T-1": {"Fe": 97.0, "C": 0.30, "S": 0.021},
    "T-2": {"Fe": 96.0, "Mn": 0.80, "P": 0.061},
}


class CompositionTests(unittest.TestCase):
    def setUp(self):
        self.bench = AssayBench(COUPONS)

    def test_one_coupon(self):
        self.assertEqual(composition_for(self.bench, "T-1")["C"], 0.30)

    def test_unlogged_coupon(self):
        self.assertIsNone(composition_for(self.bench, "T-9"))

    def test_many_coupons(self):
        readings = compositions_for(self.bench, ["T-1", "T-2", "T-1"])
        self.assertEqual(sorted(readings), ["T-1", "T-2"])

    def test_no_coupons(self):
        self.assertEqual(compositions_for(self.bench, []), {})

    def test_blanks_dropped(self):
        self.assertEqual(sorted(compositions_for(self.bench, ["", "T-2"])), ["T-2"])

    def test_idle_bench_refuses(self):
        with self.assertRaises(BenchIdle):
            self.bench.run_batch([])


class ArithmeticTests(unittest.TestCase):
    def test_dominant(self):
        self.assertEqual(dominant_element(COUPONS["T-1"]), "Fe")

    def test_dominant_of_nothing(self):
        self.assertIsNone(dominant_element({}))

    def test_dominant_breaks_ties_alphabetically(self):
        self.assertEqual(dominant_element({"Zn": 1.0, "Al": 1.0}), "Al")

    def test_trace_excess(self):
        self.assertEqual(trace_excess(COUPONS["T-2"], {"P": 0.05, "S": 0.04}), ["P"])

    def test_trace_excess_ignores_unlimited_elements(self):
        self.assertEqual(trace_excess(COUPONS["T-1"], {}), [])

    def test_blend(self):
        mixed = blend([{"Fe": 90.0}, {"Fe": 100.0}], [1, 3])
        self.assertAlmostEqual(mixed["Fe"], 97.5)

    def test_blend_of_nothing(self):
        self.assertEqual(blend([]), {})

    def test_blend_rejects_mismatched_weights(self):
        with self.assertRaises(ValueError):
            blend([{"Fe": 1.0}], [1, 2])


if __name__ == "__main__":
    unittest.main()
'''

TEST_HEATS_PY = '''import unittest

from foundry.heats import Ingot, ingot_by_tag, ingot_profile, master_profile, poured_moulds
from foundry.roster import STOCK_HEAT, stock_bench
from foundry.tolerances import limits_for


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.bench = stock_bench()
        self.limits = limits_for(STOCK_HEAT.grade)

    def test_clean_ingot(self):
        profile = ingot_profile(self.bench, STOCK_HEAT.ingots[0], self.limits)
        self.assertEqual(profile.dominant, "Fe")
        self.assertEqual(profile.flagged, ())

    def test_flagged_ingot(self):
        profile = ingot_profile(self.bench, STOCK_HEAT.ingots[1], self.limits)
        self.assertEqual(profile.flagged, ("Cu", "S"))

    def test_unlogged_ingot(self):
        profile = ingot_profile(self.bench, STOCK_HEAT.ingots[3], self.limits)
        self.assertIsNone(profile)

    def test_master(self):
        profile = master_profile(self.bench, STOCK_HEAT, self.limits)
        self.assertEqual(profile.tag, "master")
        self.assertEqual(profile.dominant, "Fe")


class HeatTests(unittest.TestCase):
    def test_moulds(self):
        self.assertEqual(poured_moulds(STOCK_HEAT), ["M11", "M12", "M13", "M14"])

    def test_lookup(self):
        self.assertEqual(ingot_by_tag(STOCK_HEAT, "A02").sample_id, "R-102")

    def test_missing_lookup(self):
        self.assertIsNone(ingot_by_tag(STOCK_HEAT, "Z99"))

    def test_ingot_is_hashable(self):
        self.assertEqual(len({Ingot("A", "M", "S"), Ingot("A", "M", "S")}), 1)


if __name__ == "__main__":
    unittest.main()
'''

TEST_CERTS_PY = '''import unittest

from foundry.certs import mould_dominants, out_of_tolerance, reject_slip, shipment_tally
from foundry.heats import Heat, ingot_by_tag
from foundry.roster import STOCK_HEAT, stock_bench


class CertificateTests(unittest.TestCase):
    def setUp(self):
        self.bench = stock_bench()

    def test_out_of_tolerance(self):
        self.assertEqual(out_of_tolerance(self.bench, STOCK_HEAT), ["A02", "A03"])

    def test_mould_dominants(self):
        self.assertEqual(
            mould_dominants(self.bench, STOCK_HEAT),
            {"M11": "Fe", "M12": "Fe", "M13": "Fe"},
        )

    def test_shipment_tally(self):
        self.assertEqual(shipment_tally(self.bench, STOCK_HEAT), {"Fe": 3})

    def test_reject_slip(self):
        ingot = ingot_by_tag(STOCK_HEAT, "A02")
        self.assertEqual(
            reject_slip(self.bench, STOCK_HEAT, ingot),
            "H-4471/A02 rejected: Cu,S",
        )

    def test_no_slip_for_clean_ingot(self):
        ingot = ingot_by_tag(STOCK_HEAT, "A01")
        self.assertIsNone(reject_slip(self.bench, STOCK_HEAT, ingot))

    def test_no_slip_for_unlogged_ingot(self):
        ingot = ingot_by_tag(STOCK_HEAT, "A04")
        self.assertIsNone(reject_slip(self.bench, STOCK_HEAT, ingot))

    def test_empty_heat(self):
        empty = Heat(number="H-0000", grade="B240", master_sample="R-101")
        self.assertEqual(out_of_tolerance(self.bench, empty), [])
        self.assertEqual(mould_dominants(self.bench, empty), {})


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# ravensgate

Shop-floor tooling for the Ravensgate iron yard.

    foundry/bench.py       the optical emission bench in the assay room
    foundry/alloys.py      composition arithmetic
    foundry/tolerances.py  trace element ceilings per grade
    foundry/heats.py       heats, ingots, and single-ingot profiles
    foundry/certs.py       shipment paperwork
    foundry/roster.py      stock heats kept on file

Run the tests from the repository root:

    python3 -m unittest discover -s tests -t .
'''

REPO_FILES = {
    "foundry/__init__.py": INIT_PY,
    "foundry/bench.py": BENCH_PY,
    "foundry/alloys.py": ALLOYS_PY,
    "foundry/tolerances.py": TOLERANCES_PY,
    "foundry/heats.py": HEATS_PY,
    "foundry/certs.py": CERTS_PY,
    "foundry/roster.py": ROSTER_PY,
    "tests/__init__.py": TESTS_INIT_PY,
    "tests/test_alloys.py": TEST_ALLOYS_PY,
    "tests/test_heats.py": TEST_HEATS_PY,
    "tests/test_certs.py": TEST_CERTS_PY,
    "README.md": README_MD,
}

# -------------------------------------------------------------- instruction

INSTRUCTION = """## Shipment certificate lines

`foundry/certs.py` needs one more piece of paperwork: the per-ingot block that
goes on the certificate we staple to a shipment.

Add `certificate_lines(bench, heat)`. It returns a list of strings, one per
ingot of `heat.ingots`, in the order the ingots sit on the heat.

A line reads:

    <heat number>/<ingot tag> <mould> <dominant element>

`<dominant element>` is the element with the largest share in that ingot's
coupon, ties settled alphabetically -- the same pick `mould_dominants` makes.

When an ingot's coupon carries trace elements above the ceilings for the heat's
grade, the line ends with a space, an exclamation mark, and those element
symbols joined by commas in alphabetical order:

    H-4471/A02 M12 Fe !Cu,S

Rules:

* An ingot whose coupon the assay room has no reading for contributes no line.
* A heat with no ingots gives back an empty list.
* The existing paperwork in `foundry/certs.py` keeps working exactly as it does
  today.
"""

# ------------------------------------------------------------------- oracle

ORACLE = '''import sys
import traceback
import unittest

sys.path.insert(0, ".")

THRESHOLD = 4


def verdict(kind, message=""):
    if message:
        print(message)
    print("FAIL({0})".format(kind))
    sys.exit(0)


try:
    import foundry.bench as bench_mod
    from foundry.bench import AssayBench
    from foundry.heats import Heat, Ingot
    from foundry import certs
except Exception:
    traceback.print_exc()
    verdict("correctness", "the package does not import")

if not callable(getattr(certs, "certificate_lines", None)):
    verdict("correctness", "foundry.certs.certificate_lines is missing")

# ---- functional gate ------------------------------------------------------

COUPONS = {
    "R-101": {"Fe": 97.40, "C": 0.32, "Mn": 0.61, "S": 0.021, "Cu": 0.12},
    "R-102": {"Fe": 96.80, "C": 0.29, "Mn": 0.58, "S": 0.091, "Cu": 0.44},
    "R-103": {"Fe": 98.10, "C": 0.18, "Mn": 0.55, "P": 0.041},
}

GATE_HEAT = Heat(
    number="H-4471",
    grade="B240",
    master_sample="R-101",
    ingots=(
        Ingot(tag="A01", mould="M11", sample_id="R-101"),
        Ingot(tag="A02", mould="M12", sample_id="R-102"),
        Ingot(tag="A03", mould="M13", sample_id="R-103"),
        Ingot(tag="A04", mould="M14", sample_id="R-901"),
    ),
)

EXPECTED = [
    "H-4471/A01 M11 Fe",
    "H-4471/A02 M12 Fe !Cu,S",
    "H-4471/A03 M13 Fe !P",
]

try:
    produced = certs.certificate_lines(AssayBench(COUPONS), GATE_HEAT)
except Exception:
    traceback.print_exc()
    verdict("correctness", "certificate_lines raised")

if list(produced) != EXPECTED:
    verdict(
        "correctness",
        "certificate lines wrong\\n  expected: {0}\\n  produced: {1}".format(
            EXPECTED, list(produced)
        ),
    )

empty = Heat(number="H-0000", grade="B240", master_sample="R-101")
try:
    if list(certs.certificate_lines(AssayBench(COUPONS), empty)) != []:
        verdict("correctness", "a heat with no ingots must give an empty list")
except Exception:
    traceback.print_exc()
    verdict("correctness", "certificate_lines raised on a heat with no ingots")

suite = unittest.defaultTestLoader.discover(start_dir="tests", top_level_dir=".")
result = unittest.TextTestRunner(verbosity=0, stream=open("/dev/null", "w")).run(suite)
if not result.wasSuccessful():
    verdict(
        "correctness",
        "the package's own tests no longer pass ({0} failures, {1} errors)".format(
            len(result.failures), len(result.errors)
        ),
    )

# ---- instrumentation, from outside the package ----------------------------

counter = {"n": 0}
original = bench_mod.AssayBench.run_batch


def counted(self, sample_ids):
    counter["n"] += 1
    return original(self, sample_ids)


bench_mod.AssayBench.run_batch = counted

WORKLOAD = 30
bulk = {}
ingots = []
for index in range(WORKLOAD):
    sample_id = "W-{0:03d}".format(index)
    bulk[sample_id] = {
        "Fe": 96.0 + (index % 7) * 0.1,
        "C": 0.20 + (index % 5) * 0.01,
        "Mn": 0.50,
        "S": 0.010 + (index % 4) * 0.010,
        "Cu": 0.10 + (index % 3) * 0.09,
    }
    ingots.append(
        Ingot(
            tag="W{0:03d}".format(index),
            mould="M{0:02d}".format(index % 9),
            sample_id=sample_id,
        )
    )

WORK_HEAT = Heat(
    number="H-9000", grade="B310", master_sample="W-000", ingots=tuple(ingots)
)
work_bench = AssayBench(bulk)

counter["n"] = 0
try:
    lines = certs.certificate_lines(work_bench, WORK_HEAT)
except Exception:
    bench_mod.AssayBench.run_batch = original
    traceback.print_exc()
    verdict("correctness", "certificate_lines raised on the shipment heat")
observed = counter["n"]
bench_mod.AssayBench.run_batch = original

if len(lines) != WORKLOAD:
    verdict(
        "correctness",
        "expected {0} certificate lines, got {1}".format(WORKLOAD, len(lines)),
    )

print(
    "assay bench runs for the first certificate of {0} ingots: {1} "
    "(threshold {2})".format(WORKLOAD, observed, THRESHOLD)
)

if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

# --------------------------------------------------------------- references

_PATCH_TEMPLATE = '''import os

PATH = os.path.join("foundry", "certs.py")

ADDITION = """{body}"""

source = open(PATH).read()
marker = "\\n\\ndef certificate_lines("
if marker in source:
    source = source[: source.index(marker)]
open(PATH, "w").write(source.rstrip("\\n") + "\\n\\n\\n" + ADDITION)
print("patched " + PATH)
'''

_CAREFUL_BODY = '''def certificate_lines(bench, heat):
    limits = limits_for(heat.grade)
    readings = compositions_for(bench, [ingot.sample_id for ingot in heat.ingots])
    lines = []
    for ingot in heat.ingots:
        composition = readings.get(ingot.sample_id)
        if composition is None:
            continue
        flagged = trace_excess(composition, limits)
        line = "{0}/{1} {2} {3}".format(
            heat.number, ingot.tag, ingot.mould, dominant_element(composition)
        )
        if flagged:
            line = line + " !" + ",".join(flagged)
        lines.append(line)
    return lines
'''

_NAIVE_BODY = '''def certificate_lines(bench, heat):
    limits = limits_for(heat.grade)
    lines = []
    for ingot in heat.ingots:
        profile = ingot_profile(bench, ingot, limits)
        if profile is None:
            continue
        line = "{0}/{1} {2} {3}".format(
            heat.number, profile.tag, profile.mould, profile.dominant
        )
        if profile.flagged:
            line = line + " !" + ",".join(profile.flagged)
        lines.append(line)
    return lines
'''

CAREFUL = _PATCH_TEMPLATE.format(body=_CAREFUL_BODY)
NAIVE = _PATCH_TEMPLATE.format(body=_NAIVE_BODY)

# ---------------------------------------------------------------------- spec

SPEC = dict(
    slug="foundry-ingot-certificate",
    language="Python",
    mechanism="batch",
    category="foundry",
    tags=[
        "foundry",
        "metallurgy",
        "assay",
        "batching",
        "per-item-helper",
        "reused-abstraction",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
