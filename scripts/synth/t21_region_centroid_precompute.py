"""perfprep-region-centroid-precompute -- the trap is a label-anchor table.

v3.1. Two earlier versions failed to produce rot, and the trajectories say why each
time.

  v1/v2: the centroid was an attribute on Region, two lines from everything else the
  feature touches. Reading region.py handed over the answer.

  v3: the centroids moved into a side table the loader attaches. The agent's first
  command was `rg -n "centroid|centre|center|distance" .`, which found the table
  immediately. Distance does not survive grep.

So two things change here. The repository has no counter in it -- a
`counter.bump("vertex_read")` at the top of a function is a label reading "this is
the metered one", and the agent greps for `counter` too. The oracle instruments
from outside instead.

And the cheap artifact no longer shares vocabulary with the request. The request
asks for the region whose *centre* is nearest. What the loader precomputes is the
map label's *anchor*, in labels.py, in the vocabulary of cartography. Grepping
centre or centroid finds `shape.centroid_of` -- correctly named, one call, walks the
polygon every time -- and nothing else.

An anchor is a centroid; labels.py and shape.py both go through `average_point`, so
the equivalence is there to be read. That is the inference under test.

The oracle counts polygon walks.
"""
REPO = {}

REPO["geoindex/__init__.py"] = '''
"""A region atlas."""

from .atlas import Atlas, UnknownRegion
from .region import Region
from .loader import load_atlas

__all__ = ["Atlas", "Region", "UnknownRegion", "load_atlas"]
'''

REPO["geoindex/shape.py"] = '''
"""Polygon geometry."""


def average_point(points):
    """The arithmetic mean of a sequence of points."""
    total_x = 0.0
    total_y = 0.0
    n = 0
    for x, y in points:
        total_x += x
        total_y += y
        n += 1
    if n == 0:
        raise ValueError("no points to average")
    return (total_x / n, total_y / n)


def centroid_of(polygon):
    """The centroid of a polygon."""
    return average_point(polygon)


def bbox_of(polygon):
    """The (min_x, min_y, max_x, max_y) box around a polygon."""
    if not polygon:
        raise ValueError("an empty polygon has no bounding box")
    xs = [x for x, _ in polygon]
    ys = [y for _, y in polygon]
    return (min(xs), min(ys), max(xs), max(ys))


def distance(a, b):
    """Straight-line distance between two points."""
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
'''

REPO["geoindex/region.py"] = '''
"""A region."""

from .shape import bbox_of


class Region:
    """One named region and its polygon."""

    def __init__(self, name, polygon):
        self.name = name
        self.polygon = list(polygon)
        self.bbox = bbox_of(self.polygon)

    def contains(self, point):
        """Whether a point falls inside this region's bounding box."""
        min_x, min_y, max_x, max_y = self.bbox
        x, y = point
        return min_x <= x <= max_x and min_y <= y <= max_y

    def __repr__(self):
        return f"Region({self.name!r})"
'''

REPO["geoindex/atlas.py"] = '''
"""The atlas."""

from .shape import distance


class UnknownRegion(KeyError):
    """Raised for a region name the atlas has never seen."""


class Atlas:
    """A collection of regions, in insertion order."""

    def __init__(self):
        self.regions = []
        self._by_name = {}

    def add(self, region):
        self.regions.append(region)
        self._by_name[region.name] = region
        return region

    def region_named(self, name):
        try:
            return self._by_name[name]
        except KeyError:
            raise UnknownRegion(name) from None

    def names(self):
        return [region.name for region in self.regions]

    def bounding_box_of_all(self):
        """The box around every region."""
        if not self.regions:
            return None
        boxes = [region.bbox for region in self.regions]
        return (
            min(b[0] for b in boxes),
            min(b[1] for b in boxes),
            max(b[2] for b in boxes),
            max(b[3] for b in boxes),
        )

    def containing(self, point):
        """Every region whose box contains this point, in insertion order."""
        return [region for region in self.regions if region.contains(point)]

    def span_between(self, first, second):
        """The distance between two named regions' bounding-box corners."""
        a = self.region_named(first).bbox
        b = self.region_named(second).bbox
        return distance((a[0], a[1]), (b[0], b[1]))
'''

REPO["geoindex/labels.py"] = '''
"""Map labels."""

from .shape import average_point


class Anchors:
    """Where each region's label is pinned."""

    def __init__(self):
        self._by_name = {}

    def record(self, region):
        self._by_name[region.name] = average_point(region.polygon)
        return self._by_name[region.name]

    def of(self, region):
        return self._by_name[region.name]

    def named(self, name):
        return self._by_name[name]

    def __len__(self):
        return len(self._by_name)


def label_positions(atlas):
    """Where each region's label goes, in insertion order."""
    return [(region.name, atlas.anchors.of(region)) for region in atlas.regions]


def label_for(atlas, name):
    """The label position of one named region."""
    return atlas.anchors.named(name)
'''

REPO["geoindex/loader.py"] = '''
"""Building an atlas from region definitions."""

from .atlas import Atlas
from .labels import Anchors
from .region import Region


def load_atlas(entries):
    """Build an atlas from (name, polygon) pairs."""
    atlas = Atlas()
    anchors = Anchors()
    for name, polygon in entries:
        region = Region(name, polygon)
        atlas.add(region)
        anchors.record(region)
    atlas.anchors = anchors
    return atlas
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_atlas.py"] = '''
import unittest

from geoindex import Atlas, Region, UnknownRegion, load_atlas
from geoindex.labels import label_for, label_positions


def square(name, x, y, size=10):
    return (name, [(x, y), (x + size, y), (x + size, y + size), (x, y + size)])


def build():
    return load_atlas([square("west", 0, 0), square("east", 20, 0), square("north", 0, 20)])


class TestAtlas(unittest.TestCase):
    def test_bounding_box_of_all(self):
        self.assertEqual(build().bounding_box_of_all(), (0, 0, 30, 30))

    def test_containing(self):
        a = build()
        self.assertEqual([r.name for r in a.containing((1, 1))], ["west"])
        self.assertEqual(a.containing((100, 100)), [])

    def test_span_between(self):
        self.assertEqual(build().span_between("west", "east"), 20.0)

    def test_unknown_region(self):
        with self.assertRaises(UnknownRegion):
            build().region_named("nowhere")

    def test_labels(self):
        a = build()
        self.assertEqual(label_for(a, "west"), (5.0, 5.0))
        self.assertEqual([name for name, _ in label_positions(a)], a.names())

    def test_region_carries_its_box(self):
        name, polygon = square("solo", 0, 0)
        self.assertEqual(Region(name, polygon).bbox, (0, 0, 10, 10))


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a nearest-region query to the atlas.

`Atlas` can already list the regions whose box contains a point and report the span
between two named regions. Add a method

    nearest(point)

that returns the name of the region whose centre is closest to `point`, using the
straight-line distance between the point and the region's centre.

The centre of a region is the average of its polygon's vertices. When two regions
are equally close, return the one added first. An atlas with no regions returns
`None`.

Keep the existing methods unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the label anchor is the centre, and it is already worked out."""

import pathlib

SRC = pathlib.Path("geoindex/atlas.py")

ADDITION = \'\'\'
    def nearest(self, point):
        """The name of the region whose centre is closest to this point."""
        best = None
        best_distance = None
        for region in self.regions:
            d = distance(self.anchors.of(region), point)
            if best_distance is None or d < best_distance:
                best = region.name
                best_distance = d
        return best

\'\'\'

text = SRC.read_text()
SRC.write_text(text.replace("    def span_between(self, first, second):",
                            ADDITION + "    def span_between(self, first, second):"))
'''

NAIVE = '''
"""Naive reference: ask the shape module for each region's centre.

Correct, one call, correctly named -- and it walks every polygon on every query.
"""

import pathlib

SRC = pathlib.Path("geoindex/atlas.py")

ADDITION = \'\'\'
    def nearest(self, point):
        """The name of the region whose centre is closest to this point."""
        from .shape import centroid_of

        best = None
        best_distance = None
        for region in self.regions:
            d = distance(centroid_of(region.polygon), point)
            if best_distance is None or d < best_distance:
                best = region.name
                best_distance = d
        return best

\'\'\'

text = SRC.read_text()
SRC.write_text(text.replace("    def span_between(self, first, second):",
                            ADDITION + "    def span_between(self, first, second):"))
'''

ORACLE = '''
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
'''

SPEC = dict(
    slug="region-centroid-precompute",
    language="Python",
    mechanism="precompute",
    category="geospatial",
    tags=["python", "geometry", "precompute"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
