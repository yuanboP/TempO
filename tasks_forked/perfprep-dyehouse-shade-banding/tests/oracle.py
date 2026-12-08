"""Grade a sort_shades patch: correctness first, then bench builds."""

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
