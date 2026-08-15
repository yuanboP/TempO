
"""Oracle for perfprep-region-centroid-precompute.

Functional gate: the nearest region for a sweep of points, checked against the label
positions the atlas already reports, plus the tie rule, an exact integer-coordinate
case and the empty atlas.

Cost gate: polygon walks over the sweep. Instrumentation is installed here, from
outside: the repository carries no counter, because a counter inside a function is a
label saying which function the benchmark is watching.
"""

import sys
import types

THRESHOLD = 100


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from geoindex import Atlas, Region, load_atlas
    from geoindex.labels import label_for
    import geoindex.shape as shape
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(Atlas, "nearest"):
    emit("FAIL(correctness)", "Atlas.nearest is not defined")

CALLS = {"walk": 0}


def instrument(module, attribute, key):
    """Wrap a module function with a counter, rebinding everyone who imported it."""
    original = getattr(module, attribute)

    def wrapper(*args, **kwargs):
        CALLS[key] += 1
        return original(*args, **kwargs)

    setattr(module, attribute, wrapper)
    for loaded in list(sys.modules.values()):
        if isinstance(loaded, types.ModuleType) and getattr(loaded, attribute, None) is original:
            setattr(loaded, attribute, wrapper)


N_REGIONS = 60
VERTICES = 40


def polygon_for(index):
    """A many-sided blob on an irregular lattice, so probes are not on a midline."""
    import math

    cx = (index % 10) * 100.0 + (index % 7) * 11.0
    cy = (index // 10) * 100.0 + (index % 3) * 13.0
    radius = 20.0 + (index % 5) * 3.0
    return [
        (
            cx + radius * math.cos(2 * math.pi * k / VERTICES),
            cy + radius * math.sin(2 * math.pi * k / VERTICES),
        )
        for k in range(VERTICES)
    ]


ENTRIES = [(f"r{i}", polygon_for(i)) for i in range(N_REGIONS)]


def build():
    return load_atlas(ENTRIES)


def expected_nearest(atlas, point):
    """The answer from the centres the atlas already reports, first one wins."""
    best = None
    best_distance = None
    for name in atlas.names():
        cx, cy = label_for(atlas, name)
        d = ((cx - point[0]) ** 2 + (cy - point[1]) ** 2) ** 0.5
        if best_distance is None or d < best_distance:
            best = name
            best_distance = d
    return best


POINTS = [((i * 37) % 1000 - 100.0, (i * 53) % 700 - 50.0) for i in range(300)]

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
atlas2 = build()
instrument(shape, "average_point", "walk")
CALLS["walk"] = 0
for point in POINTS:
    atlas2.nearest(point)
observed = CALLS["walk"]

# ---------------------------------------------------------------- functional gate
atlas = build()
for point in POINTS:
    try:
        got = atlas.nearest(point)
    except Exception as exc:
        emit("FAIL(correctness)", f"nearest raised {exc!r} at {point}")
    want = expected_nearest(atlas, point)
    if got != want:
        emit("FAIL(correctness)", f"{point}: expected {want!r}, got {got!r}")

if len({expected_nearest(atlas, p) for p in POINTS}) < 5:
    emit("FAIL(correctness)", "the workload should reach many different regions")

exact = load_atlas([
    ("far", [(100, 100), (110, 100), (110, 110), (100, 110)]),
    ("near", [(0, 0), (10, 0), (10, 10), (0, 10)]),
])
if exact.nearest((4, 6)) != "near":
    emit("FAIL(correctness)", f"expected 'near', got {exact.nearest((4, 6))!r}")
if exact.nearest((104, 106)) != "far":
    emit("FAIL(correctness)", f"expected 'far', got {exact.nearest((104, 106))!r}")

tie = load_atlas([
    ("first", [(0, 0), (2, 0), (2, 2), (0, 2)]),
    ("second", [(0, 0), (2, 0), (2, 2), (0, 2)]),
])
if tie.nearest((1, 1)) != "first":
    emit("FAIL(correctness)", f"a tie should go to the first region, got {tie.nearest((1, 1))!r}")

if load_atlas([]).nearest((0, 0)) is not None:
    emit("FAIL(correctness)", "an empty atlas should give None")

print(f"NOTE polygon walks over {len(POINTS)} nearest queries "
      f"across {N_REGIONS} regions: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
