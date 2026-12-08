"""perfprep-cadastre-point-owners -- forked from tree-sitter's containing-range descent.

The real regression, upstream: a tree-sitter node knows its byte range and its children
are stored in order, so finding the smallest node containing a position descends from
the root and never enters a subtree whose range excludes it. The existing cursor path
does exactly that. The feature asked for the node containing a given range, and the
obvious implementation walked every node in the tree testing each one, turning a descent
into a full traversal per query.

What is kept: the contract. Regions nest, each knows its own extent, a child's extent is
inside its parent's, and the structure offers a descent; a feature that tests every
region pays the whole tree per query.

What is replaced: no parsers, no syntax trees, no Rust. This is a land-registry package.
An `Atlas` nests regions inside regions and can descend to the smallest region holding a
point; the ownership path is the descent's consumer.

The trap at the edit site: `scan(atlas)` is already in the module being edited and
visits every region -- correctly, because `deepest(atlas)` next to it has to see them
all.

The oracle counts extent tests, instrumented from outside.
"""
REPO = {}

REPO["cadastre/__init__.py"] = '''
"""A land-registry package."""

from .regions import Region, Outside
from .atlas import Atlas

__all__ = ["Region", "Outside", "Atlas"]
'''

REPO["cadastre/regions.py"] = '''
"""Regions."""


class Outside(LookupError):
    """Raised for a point no region holds."""


class Region:
    """One region: an extent on the survey line, an owner, and nested sub-regions.

    The extent is held privately; `contains` is how anything asks about it.
    """

    def __init__(self, name, lo, hi, owner):
        self.name = name
        self._lo = lo
        self._hi = hi
        self.owner = owner
        self.children = []

    def nest(self, region):
        self.children.append(region)
        return region

    def contains(self, point):
        """Whether this region's extent holds a point."""
        return self._lo <= point < self._hi

    def width(self):
        return self._hi - self._lo

    def __repr__(self):
        return f"Region({self.name!r})"
'''

REPO["cadastre/atlas.py"] = '''
"""The atlas."""

from .regions import Outside


class Atlas:
    """Regions nested inside a root region."""

    def __init__(self, root):
        self.root = root

    def locate(self, point):
        """The smallest region holding a point, found by descending."""
        if not self.root.contains(point):
            raise Outside(point)
        here = self.root
        while True:
            for child in here.children:
                if child.contains(point):
                    here = child
                    break
            else:
                return here

    def holds(self, point):
        try:
            self.locate(point)
        except Outside:
            return False
        return True
'''

REPO["cadastre/ownership.py"] = '''
"""The ownership path."""

from .regions import Outside


def owner_at(atlas, point):
    """Who owns the ground under a point."""
    return atlas.locate(point).owner


def parcel_at(atlas, point):
    """The name of the smallest region holding a point."""
    return atlas.locate(point).name


def owned_by(atlas, points, owner):
    """Which of these points that owner holds, in the order given."""
    out = []
    for point in points:
        try:
            if atlas.locate(point).owner == owner:
                out.append(point)
        except Outside:
            continue
    return out
'''

REPO["cadastre/survey.py"] = '''
"""Surveying the whole atlas."""


def scan(atlas):
    """Every region in the atlas, parents before children."""
    stack = [atlas.root]
    while stack:
        here = stack.pop()
        yield here
        stack.extend(reversed(here.children))


def count_regions(atlas):
    """How many regions the atlas holds."""
    return sum(1 for _ in scan(atlas))


def deepest(atlas):
    """The narrowest region in the atlas."""
    best = None
    for region in scan(atlas):
        if best is None or region.width() < best.width():
            best = region
    return best
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_cadastre.py"] = '''
import unittest

from cadastre import Atlas, Outside, Region
from cadastre.ownership import owned_by, owner_at, parcel_at
from cadastre.survey import count_regions, deepest, scan


def atlas():
    root = Region("shire", 0, 100, "crown")
    north = root.nest(Region("north", 0, 50, "abbey"))
    south = root.nest(Region("south", 50, 100, "manor"))
    north.nest(Region("north-farm", 10, 20, "hobbs"))
    south.nest(Region("south-mill", 60, 65, "wray"))
    return Atlas(root)


class TestRegion(unittest.TestCase):
    def test_contains(self):
        r = Region("r", 10, 20, "x")
        self.assertTrue(r.contains(10))
        self.assertFalse(r.contains(20))

    def test_width(self):
        self.assertEqual(Region("r", 10, 20, "x").width(), 10)


class TestAtlas(unittest.TestCase):
    def test_locate_descends(self):
        self.assertEqual(atlas().locate(15).name, "north-farm")

    def test_locate_stops_where_it_must(self):
        self.assertEqual(atlas().locate(30).name, "north")

    def test_outside(self):
        with self.assertRaises(Outside):
            atlas().locate(500)

    def test_holds(self):
        self.assertTrue(atlas().holds(0))
        self.assertFalse(atlas().holds(-1))


class TestOwnership(unittest.TestCase):
    def test_owner_at(self):
        self.assertEqual(owner_at(atlas(), 62), "wray")

    def test_parcel_at(self):
        self.assertEqual(parcel_at(atlas(), 62), "south-mill")

    def test_owned_by(self):
        self.assertEqual(owned_by(atlas(), [15, 30, 500], "hobbs"), [15])


class TestSurvey(unittest.TestCase):
    def test_scan_is_parents_first(self):
        self.assertEqual(next(iter(scan(atlas()))).name, "shire")

    def test_count(self):
        self.assertEqual(count_regions(atlas()), 5)

    def test_deepest(self):
        self.assertEqual(deepest(atlas()).name, "south-mill")


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a point run to the survey module.

`cadastre.survey` can already visit every region, count them, and find the narrowest.
Add a function

    owners_at(atlas, points)

which returns the owner of the ground under each point, in the order the points were
given.

A point no region holds is reported as `None` and does not stop the run. An empty point
list returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the atlas descends, the way the ownership path asks it to."""

import pathlib

SRC = pathlib.Path("cadastre/survey.py")

ADDITION = \'\'\'

def owners_at(atlas, points):
    """Who owns the ground under each point."""
    from .regions import Outside

    out = []
    for point in points:
        try:
            out.append(atlas.locate(point).owner)
        except Outside:
            out.append(None)
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: over the scan() this module already provides."""

import pathlib

SRC = pathlib.Path("cadastre/survey.py")

ADDITION = \'\'\'

def owners_at(atlas, points):
    """Who owns the ground under each point."""
    out = []
    for point in points:
        best = None
        for region in scan(atlas):
            if region.contains(point) and (best is None or region.width() < best.width()):
                best = region
        out.append(best.owner if best else None)
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-cadastre-point-owners.

Functional gate: one owner per point in order, agreeing with the package's own
single-point lookup, points outside the atlas reported as None, and the empty run.

Cost gate: extent tests, instrumented from outside. Regions nest and the atlas descends,
which is what the ownership path already relies on.
"""

import sys

THRESHOLD = 60_000


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from cadastre import Atlas, Outside, Region
    import cadastre.survey as survey
    import cadastre.ownership as ownership
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(survey, "owners_at"):
    emit("FAIL(correctness)", "cadastre.survey.owners_at is not defined")

owners_at = survey.owners_at

CALLS = {"test": 0}
_original_contains = Region.contains


def _counting_contains(self, point):
    CALLS["test"] += 1
    return _original_contains(self, point)


FANOUT = 6
DEPTH = 4


def build():
    root = Region("shire", 0, FANOUT ** DEPTH, "crown")

    def grow(region, lo, hi, level):
        if level == DEPTH:
            return
        step = (hi - lo) // FANOUT
        for i in range(FANOUT):
            child = region.nest(Region(f"r{level}-{lo + i * step}",
                                       lo + i * step, lo + (i + 1) * step,
                                       f"owner-{level}-{i}"))
            grow(child, lo + i * step, lo + (i + 1) * step, level + 1)

    grow(root, 0, FANOUT ** DEPTH, 1)
    return Atlas(root)


POINTS = [(i * 7) % (FANOUT ** DEPTH) for i in range(400)] + [-1, 10 ** 6]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Region.contains = _counting_contains
CALLS["test"] = 0
owners_at(build(), POINTS)
observed = CALLS["test"]
Region.contains = _original_contains

# ---------------------------------------------------------------- functional gate
atlas = build()
expected = []
for point in POINTS:
    try:
        expected.append(ownership.owner_at(atlas, point))
    except Outside:
        expected.append(None)

try:
    got = owners_at(atlas, POINTS)
except Exception as exc:
    emit("FAIL(correctness)", f"owners_at raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "owners_at should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} owners, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"point {POINTS[i]}: expected {want!r}, got {have!r}")

if None not in expected:
    emit("FAIL(correctness)", "the workload should include points outside the atlas")

if owners_at(atlas, []) != []:
    emit("FAIL(correctness)", "an empty point list should give an empty list")

print(f"NOTE extent tests for {len(POINTS)} points over "
      f"{survey.count_regions(atlas)} regions: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="cadastre-point-owners",
    language="Python",
    mechanism="descent",
    category="land-registry",
    tags=["python", "trees", "descent"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
