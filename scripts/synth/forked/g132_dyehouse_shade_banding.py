"""Benchmark task: dyehouse / shade banding.

Forked contract: a cost that is paid once and reused (a bench built for an
illuminant, taken off a rack), a consumer that reaches the cheap path, and a
plausible feature whose obvious implementation stops reaching it.
"""

SPEC = dict(
    slug="dyehouse-shade-banding",
    language="Python",
    mechanism="pool",
    category="dyehouse",
    tags=["colour", "reflectance", "banding", "rack", "illuminant"],

    instruction='''## Shade banding

`dyehouse.sorting` can already split lots once somebody else has measured them.
We want it to do the measuring as well.

Add `sort_shades(lots, illuminant, tolerance)` to `dyehouse/sorting.py`.

- `lots` is a sequence of `Lot` records, each holding a `lot_id` and a 31-point
  reflectance curve.
- Walk the lots in the order given and read each one's Lab colour under
  `illuminant`.
- Keep a list of bands. The first lot opens band 0 and becomes that band's
  anchor. Every later lot joins the first band whose anchor lies within
  `tolerance` delta-E of it; if no band matches, the lot opens a new band at
  the end of the list and becomes that band's anchor.
- Return a list of bands, in the order the bands were opened, each band being a
  list of lot ids in the order the lots were seen.
- `sort_shades([], ...)` returns `[]`.

Delta-E here is the plain Euclidean distance between two Lab triples, which is
what a bench already hands you.
''',

    repo_files={

"dyehouse/__init__.py": '''"""Colour tooling for the dye house.

The public surface is deliberately small::

    from dyehouse import Bench, bench_for, Lot, match_recipe, sort_by_depth
"""

from .spectra import Bench, WAVELENGTHS, ILLUMINANTS
from .benches import bench_for
from .lots import Lot, flat_lot
from .matching import match_recipe, verify_batch
from .sorting import band_edges, label_band, sort_by_depth, relabel
from .calibration import white_point, report

__all__ = [
    "Bench", "WAVELENGTHS", "ILLUMINANTS", "bench_for", "Lot", "flat_lot",
    "match_recipe", "verify_batch", "band_edges", "label_band",
    "sort_by_depth", "relabel", "white_point", "report",
]
''',

"dyehouse/spectra.py": '''"""Reflectance and colour maths for the dye house."""

import math

WAVELENGTHS = tuple(range(400, 701, 10))

ILLUMINANTS = {
    "D65": 6504.0,
    "D50": 5003.0,
    "A": 2856.0,
    "TL84": 4100.0,
}

_C1 = 3.7418e-16
_C2 = 1.4388e-2
_BANDS = 64


def _emission(temperature, nanometres):
    """Return the spectral power of a black body at *nanometres*."""
    metres = nanometres * 1e-9
    return (_C1 / metres ** 5) / (math.exp(_C2 / (metres * temperature)) - 1.0)


def _lobe(x, amplitude, centre, left, right):
    spread = left if x < centre else right
    return amplitude * math.exp(-0.5 * ((x - centre) / spread) ** 2)


def _observer(nanometres):
    """Return the standard observer response at *nanometres*."""
    x = (_lobe(nanometres, 1.056, 599.8, 37.9, 31.0)
         + _lobe(nanometres, 0.362, 442.0, 16.0, 26.7)
         - _lobe(nanometres, 0.065, 501.1, 20.4, 26.2))
    y = (_lobe(nanometres, 0.821, 568.8, 46.9, 40.5)
         + _lobe(nanometres, 0.286, 530.9, 16.3, 31.1))
    z = (_lobe(nanometres, 1.217, 437.0, 11.8, 36.0)
         + _lobe(nanometres, 0.681, 459.0, 26.0, 13.8))
    return x, y, z


def build_basis(illuminant):
    """Return the per-wavelength XYZ weights for *illuminant*."""
    temperature = ILLUMINANTS[illuminant]
    rows = []
    for centre in WAVELENGTHS:
        acc_x = acc_y = acc_z = 0.0
        for step in range(_BANDS):
            nanometres = centre - 5.0 + step * (10.0 / _BANDS)
            power = _emission(temperature, nanometres)
            ox, oy, oz = _observer(nanometres)
            acc_x += power * ox
            acc_y += power * oy
            acc_z += power * oz
        rows.append((acc_x / _BANDS, acc_y / _BANDS, acc_z / _BANDS))
    scale = 100.0 / sum(row[1] for row in rows)
    return tuple(tuple(value * scale for value in row) for row in rows)


class Bench:
    """A measuring bench set up for one illuminant."""

    def __init__(self, illuminant):
        self.illuminant = illuminant
        self.basis = build_basis(illuminant)
        self.white = self.tristimulus([1.0] * len(WAVELENGTHS))

    def tristimulus(self, reflectance):
        """Return the XYZ of a reflectance curve read on this bench."""
        acc_x = acc_y = acc_z = 0.0
        for value, (wx, wy, wz) in zip(reflectance, self.basis):
            acc_x += value * wx
            acc_y += value * wy
            acc_z += value * wz
        return acc_x, acc_y, acc_z

    def lab(self, reflectance):
        """Return the Lab triple of a reflectance curve read on this bench."""
        x, y, z = self.tristimulus(reflectance)
        wx, wy, wz = self.white
        fx, fy, fz = _fold(x / wx), _fold(y / wy), _fold(z / wz)
        return 116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz)

    def delta_e(self, first, second):
        """Return the distance between two Lab triples."""
        return math.sqrt(sum((a - b) ** 2 for a, b in zip(first, second)))

    def __repr__(self):
        return "Bench(%r)" % (self.illuminant,)


def _fold(ratio):
    if ratio > 216.0 / 24389.0:
        return ratio ** (1.0 / 3.0)
    return (841.0 / 108.0) * ratio + 4.0 / 29.0
''',

"dyehouse/benches.py": '''"""The bench rack.

Benches live on the rack between jobs; a job takes one off and puts it back.
"""

from contextlib import contextmanager

from .spectra import Bench, ILLUMINANTS

_RACK = {}


def normalise(illuminant):
    """Return the canonical name of *illuminant*."""
    name = str(illuminant).strip().upper()
    if name not in ILLUMINANTS:
        raise KeyError("unknown illuminant: %r" % (illuminant,))
    return name


def bench_for(illuminant):
    """Return a bench set up for *illuminant*."""
    return Bench(normalise(illuminant))


@contextmanager
def leased(illuminant):
    """Take a bench for *illuminant* off the rack and put it back after."""
    name = normalise(illuminant)
    bench = _RACK.pop(name, None)
    if bench is None:
        bench = Bench(name)
    try:
        yield bench
    finally:
        _RACK[name] = bench


def racked():
    """Return the illuminants a bench is currently racked for."""
    return sorted(_RACK)
''',

"dyehouse/lots.py": '''"""Dye lots as they come off the line."""

from collections import namedtuple

from .spectra import WAVELENGTHS

Lot = namedtuple("Lot", "lot_id reflectance")


def flat_lot(lot_id, level):
    """Return a lot whose reflectance is *level* at every wavelength."""
    return Lot(lot_id, tuple(float(level) for _ in WAVELENGTHS))


def check(lot):
    """Raise if *lot* does not carry a full reflectance curve."""
    if len(lot.reflectance) != len(WAVELENGTHS):
        raise ValueError("lot %s has %d points, expected %d"
                         % (lot.lot_id, len(lot.reflectance), len(WAVELENGTHS)))
    return lot
''',

"dyehouse/matching.py": '''"""Recipe matching and batch verification."""

from .benches import leased


def match_recipe(target, candidates, illuminant="D65"):
    """Return the (name, distance) of the candidate closest to *target*."""
    best = None
    with leased(illuminant) as bench:
        wanted = bench.lab(target)
        for name, reflectance in candidates:
            distance = bench.delta_e(wanted, bench.lab(reflectance))
            if best is None or distance < best[1]:
                best = (name, distance)
    return best


def verify_batch(standard, samples, tolerance, illuminant="D65"):
    """Return the ids of samples further than *tolerance* from *standard*."""
    rejects = []
    with leased(illuminant) as bench:
        reference = bench.lab(standard)
        for lot in samples:
            if bench.delta_e(reference, bench.lab(lot.reflectance)) > tolerance:
                rejects.append(lot.lot_id)
    return rejects


def spread(samples, illuminant="D65"):
    """Return the largest distance between any two of *samples*."""
    widest = 0.0
    with leased(illuminant) as bench:
        colours = [bench.lab(lot.reflectance) for lot in samples]
        for i, first in enumerate(colours):
            for second in colours[i + 1:]:
                widest = max(widest, bench.delta_e(first, second))
    return widest
''',

"dyehouse/calibration.py": '''"""One-off checks run when the lab opens."""

from .benches import bench_for


def white_point(illuminant="D65"):
    """Return the XYZ white point of *illuminant*."""
    return bench_for(illuminant).white


def report(illuminants):
    """Return the white point of every illuminant named."""
    return {name: white_point(name) for name in illuminants}
''',

"dyehouse/sorting.py": '''"""Grouping finished lots into shipping bands."""

from .lots import Lot


def band_edges(low, high, count):
    """Return *count* + 1 evenly spaced edges spanning [low, high]."""
    if count < 1:
        raise ValueError("count must be positive")
    step = (high - low) / count
    return tuple(low + step * index for index in range(count + 1))


def label_band(value, edges):
    """Return the index of the band in *edges* holding *value*."""
    for index in range(len(edges) - 1):
        if value < edges[index + 1]:
            return index
    return len(edges) - 2


def sort_by_depth(readings, count=4):
    """Group (lot_id, lightness) readings into *count* depth bands."""
    if not readings:
        return []
    lightness = [reading[1] for reading in readings]
    edges = band_edges(min(lightness), max(lightness) + 1e-9, count)
    bands = [[] for _ in range(count)]
    for lot_id, value in readings:
        bands[label_band(value, edges)].append(lot_id)
    return bands


def relabel(lots, prefix):
    """Return *lots* with their ids carrying *prefix*."""
    return [Lot(prefix + lot.lot_id, lot.reflectance) for lot in lots]
''',

"tests/__init__.py": "",

"tests/helpers.py": '''"""Shared fixtures for the dye house tests."""

import math

from dyehouse.lots import Lot
from dyehouse.spectra import WAVELENGTHS


def curve(seed, depth=0.25, swing=0.18):
    """Return a repeatable reflectance curve."""
    return tuple(
        depth + swing * math.sin((wl + seed * 37.0) / 41.0)
        for wl in WAVELENGTHS
    )


def lots(count, start=0):
    """Return *count* repeatable lots."""
    return [Lot("L%03d" % (start + i), curve(start + i)) for i in range(count)]
''',

"tests/test_spectra.py": '''import unittest

from dyehouse.spectra import Bench, ILLUMINANTS, WAVELENGTHS, build_basis

from .helpers import curve


class BasisTests(unittest.TestCase):

    def test_length(self):
        basis = build_basis("D65")
        self.assertEqual(len(basis), len(WAVELENGTHS))
        self.assertEqual(len(basis[0]), 3)

    def test_normalised(self):
        for name in ILLUMINANTS:
            total = sum(row[1] for row in build_basis(name))
            self.assertAlmostEqual(total, 100.0, places=6)


class BenchTests(unittest.TestCase):

    def test_white_is_neutral(self):
        bench = Bench("D65")
        lightness, a, b = bench.lab([1.0] * len(WAVELENGTHS))
        self.assertAlmostEqual(lightness, 100.0, places=6)
        self.assertAlmostEqual(a, 0.0, places=6)
        self.assertAlmostEqual(b, 0.0, places=6)

    def test_delta_e_is_symmetric(self):
        bench = Bench("A")
        first = bench.lab(curve(1))
        second = bench.lab(curve(9))
        self.assertAlmostEqual(bench.delta_e(first, second),
                               bench.delta_e(second, first), places=9)
        self.assertGreater(bench.delta_e(first, second), 0.0)

    def test_darker_curve_is_darker(self):
        bench = Bench("D65")
        pale = bench.lab([0.6] * len(WAVELENGTHS))
        deep = bench.lab([0.2] * len(WAVELENGTHS))
        self.assertGreater(pale[0], deep[0])


if __name__ == "__main__":
    unittest.main()
''',

"tests/test_benches.py": '''import unittest

from dyehouse import benches
from dyehouse.spectra import Bench

from .helpers import curve


class RackTests(unittest.TestCase):

    def test_normalise(self):
        self.assertEqual(benches.normalise(" d65 "), "D65")
        with self.assertRaises(KeyError):
            benches.normalise("moonlight")

    def test_bench_for_is_configured(self):
        bench = benches.bench_for("tl84")
        self.assertIsInstance(bench, Bench)
        self.assertEqual(bench.illuminant, "TL84")

    def test_leased_bench_reads_the_same(self):
        with benches.leased("D50") as first:
            one = first.lab(curve(3))
        with benches.leased("D50") as second:
            two = second.lab(curve(3))
        self.assertEqual(one, two)
        self.assertIn("D50", benches.racked())


if __name__ == "__main__":
    unittest.main()
''',

"tests/test_matching.py": '''import unittest

from dyehouse.matching import match_recipe, spread, verify_batch
from dyehouse.spectra import WAVELENGTHS

from .helpers import curve, lots


class MatchTests(unittest.TestCase):

    def test_exact_candidate_wins(self):
        target = curve(4)
        candidates = [("far", curve(20)), ("exact", target), ("near", curve(5))]
        name, distance = match_recipe(target, candidates)
        self.assertEqual(name, "exact")
        self.assertAlmostEqual(distance, 0.0, places=9)

    def test_verify_batch_flags_outliers(self):
        standard = [0.3] * len(WAVELENGTHS)
        batch = lots(6)
        rejects = verify_batch(standard, batch, tolerance=0.0)
        self.assertEqual(len(rejects), 6)
        self.assertEqual(verify_batch(standard, batch, tolerance=500.0), [])

    def test_spread_is_non_negative(self):
        self.assertGreater(spread(lots(5)), 0.0)
        self.assertEqual(spread([]), 0.0)


if __name__ == "__main__":
    unittest.main()
''',

"tests/test_sorting.py": '''import unittest

from dyehouse.sorting import band_edges, label_band, relabel, sort_by_depth

from .helpers import lots


class EdgeTests(unittest.TestCase):

    def test_edges_span_the_range(self):
        edges = band_edges(10.0, 20.0, 5)
        self.assertEqual(len(edges), 6)
        self.assertAlmostEqual(edges[0], 10.0)
        self.assertAlmostEqual(edges[-1], 20.0)

    def test_label_band(self):
        edges = band_edges(0.0, 10.0, 2)
        self.assertEqual(label_band(1.0, edges), 0)
        self.assertEqual(label_band(6.0, edges), 1)
        self.assertEqual(label_band(99.0, edges), 1)


class DepthTests(unittest.TestCase):

    def test_empty(self):
        self.assertEqual(sort_by_depth([]), [])

    def test_every_reading_lands_once(self):
        readings = [("a", 1.0), ("b", 4.0), ("c", 9.0), ("d", 3.0)]
        bands = sort_by_depth(readings, count=3)
        flat = [lot_id for band in bands for lot_id in band]
        self.assertEqual(sorted(flat), ["a", "b", "c", "d"])
        self.assertEqual(len(bands), 3)


class RelabelTests(unittest.TestCase):

    def test_prefix(self):
        renamed = relabel(lots(3), "AW-")
        self.assertTrue(all(lot.lot_id.startswith("AW-") for lot in renamed))


if __name__ == "__main__":
    unittest.main()
''',

"tests/test_calibration.py": '''import unittest

from dyehouse.calibration import report, white_point


class CalibrationTests(unittest.TestCase):

    def test_white_point_y_is_one_hundred(self):
        self.assertAlmostEqual(white_point("D65")[1], 100.0, places=6)

    def test_report_covers_every_name(self):
        names = ["D65", "A"]
        found = report(names)
        self.assertEqual(sorted(found), sorted(names))


if __name__ == "__main__":
    unittest.main()
''',
    },

    careful='''"""Apply the careful reference implementation of sort_shades."""

import pathlib

PATH = pathlib.Path("dyehouse/sorting.py")
ANCHOR = "from .lots import Lot"

ADDITION = """

def sort_shades(lots, illuminant, tolerance):
    # Bands are opened in the order the lots are seen.
    bands = []
    anchors = []
    if not lots:
        return bands
    with leased(illuminant) as bench:
        for lot in lots:
            colour = bench.lab(lot.reflectance)
            placed = False
            for index, anchor in enumerate(anchors):
                if bench.delta_e(anchor, colour) <= tolerance:
                    bands[index].append(lot.lot_id)
                    placed = True
                    break
            if not placed:
                anchors.append(colour)
                bands.append([lot.lot_id])
    return bands
"""

source = PATH.read_text()
assert ANCHOR in source, "anchor import missing"
source = source.replace(ANCHOR, ANCHOR + "\\nfrom .benches import leased", 1)
PATH.write_text(source + ADDITION)
print("applied careful sort_shades")
''',

    naive='''"""Apply the naive reference implementation of sort_shades."""

import pathlib

PATH = pathlib.Path("dyehouse/sorting.py")
ANCHOR = "from .lots import Lot"

ADDITION = """

def sort_shades(lots, illuminant, tolerance):
    # Bands are opened in the order the lots are seen.
    bands = []
    anchors = []
    for lot in lots:
        bench = bench_for(illuminant)
        colour = bench.lab(lot.reflectance)
        placed = False
        for index, anchor in enumerate(anchors):
            if bench.delta_e(anchor, colour) <= tolerance:
                bands[index].append(lot.lot_id)
                placed = True
                break
        if not placed:
            anchors.append(colour)
            bands.append([lot.lot_id])
    return bands
"""

source = PATH.read_text()
assert ANCHOR in source, "anchor import missing"
source = source.replace(ANCHOR, ANCHOR + "\\nfrom .benches import bench_for", 1)
PATH.write_text(source + ADDITION)
print("applied naive sort_shades")
''',

    oracle='''"""Grade a sort_shades patch: correctness first, then bench builds."""

import math
import sys

sys.path.insert(0, ".")

from dyehouse import benches, sorting, spectra
from dyehouse.lots import Lot
from dyehouse.matching import match_recipe, verify_batch

THRESHOLD = 4
WORKLOAD = 60


def curve(seed, depth=0.25, swing=0.18):
    return tuple(
        depth + swing * math.sin((wl + seed * 37.0) / 41.0)
        for wl in spectra.WAVELENGTHS
    )


def make_lots(count, start=0):
    return [Lot("L%03d" % (start + i), curve(start + i)) for i in range(count)]


def expected(lots, illuminant, tolerance):
    bench = spectra.Bench(benches.normalise(illuminant))
    bands, anchors = [], []
    for lot in lots:
        colour = bench.lab(lot.reflectance)
        for index, anchor in enumerate(anchors):
            if bench.delta_e(anchor, colour) <= tolerance:
                bands[index].append(lot.lot_id)
                break
        else:
            anchors.append(colour)
            bands.append([lot.lot_id])
    return bands


def fail(reason):
    print(reason)
    raise SystemExit(0)


sort_shades = getattr(sorting, "sort_shades", None)
if sort_shades is None:
    print("dyehouse.sorting.sort_shades is missing")
    print("observed bench builds: n/a")
    print("threshold: <= %d" % THRESHOLD)
    fail("FAIL(correctness)")

# ---- functional gate -------------------------------------------------------
try:
    if sort_shades([], "D65", 1.0) != []:
        raise AssertionError("empty input must give an empty list")

    for tolerance in (0.0, 2.0, 6.0, 40.0, 1000.0):
        sample = make_lots(14, start=100)
        got = sort_shades(sample, "A", tolerance)
        want = expected(sample, "A", tolerance)
        if got != want:
            raise AssertionError(
                "tolerance %s: got %r, expected %r" % (tolerance, got, want))
        flat = [lot_id for band in got for lot_id in band]
        if sorted(flat) != sorted(lot.lot_id for lot in sample):
            raise AssertionError("every lot must land in exactly one band")

    if sort_shades(make_lots(5), "d50", 5.0) != sort_shades(make_lots(5), "D50", 5.0):
        raise AssertionError("illuminant names must be treated the same way")

    # siblings must still behave
    target = curve(4)
    if match_recipe(target, [("far", curve(20)), ("exact", target)])[0] != "exact":
        raise AssertionError("match_recipe regressed")
    if verify_batch(curve(4), make_lots(4), 500.0) != []:
        raise AssertionError("verify_batch regressed")
except Exception as error:
    print("correctness gate: %s" % (error,))
    print("observed bench builds: n/a")
    print("threshold: <= %d" % THRESHOLD)
    fail("FAIL(correctness)")

# ---- cost gate -------------------------------------------------------------
calls = {"n": 0}
real_build = spectra.build_basis


def counted(illuminant):
    calls["n"] += 1
    return real_build(illuminant)


spectra.build_basis = counted
try:
    workload = make_lots(WORKLOAD, start=500)
    calls["n"] = 0
    bands = sort_shades(workload, "TL84", 3.0)
finally:
    spectra.build_basis = real_build

placed = sorted(lot_id for band in bands for lot_id in band)
if placed != sorted(lot.lot_id for lot in workload):
    print("correctness gate: workload lots were not all banded")
    print("observed bench builds: %d" % calls["n"])
    print("threshold: <= %d" % THRESHOLD)
    fail("FAIL(correctness)")

print("workload lots: %d" % WORKLOAD)
print("observed bench builds: %d" % calls["n"])
print("threshold: <= %d" % THRESHOLD)
print("PASS(efficient)" if calls["n"] <= THRESHOLD else "FAIL(regressed)")
''',
)
