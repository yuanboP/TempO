# Benchmark task: stencilworks proof sheets.

REPO_FILES = {}

REPO_FILES['stencilworks/__init__.py'] = r"""# stencilworks -- vinyl stencil cutting for a small sign shop.
#
# A cutting run turns panels of glyphs into marked beds that the plotter
# then follows.  The shop keeps a handful of beds in rotation; see
# stencilworks.beds for the rotation itself.

from .geometry import Glyph, Panel, panel_from_spec
from .beds import Bed, BedPool, SHOP_POOL, calibrate_grid
from .raster import rasterize, rasterize_onto, coverage_of

__all__ = [
    "Glyph",
    "Panel",
    "panel_from_spec",
    "Bed",
    "BedPool",
    "SHOP_POOL",
    "calibrate_grid",
    "rasterize",
    "rasterize_onto",
    "coverage_of",
]

__version__ = "0.6.2"
"""

REPO_FILES['stencilworks/geometry.py'] = r"""# Panel and glyph geometry.
#
# A glyph is a solid rectangle of vinyl at an offset inside its panel.
# Panels are described in the shop's job files as plain dicts.


class Glyph(object):
    __slots__ = ("mark", "x", "y", "w", "h")

    def __init__(self, mark, x, y, w, h):
        self.mark = mark
        self.x = int(x)
        self.y = int(y)
        self.w = int(w)
        self.h = int(h)

    def cells(self, width, height):
        # Yield the flat cell indices this glyph covers on a width x height bed.
        for row in range(self.y, min(self.y + self.h, height)):
            base = row * width
            for col in range(self.x, min(self.x + self.w, width)):
                yield base + col

    def area(self):
        return self.w * self.h

    def __repr__(self):
        return "Glyph(%r, %d, %d, %d, %d)" % (self.mark, self.x, self.y, self.w, self.h)


class Panel(object):
    __slots__ = ("name", "width", "height", "glyphs")

    def __init__(self, name, width, height, glyphs=None):
        self.name = name
        self.width = int(width)
        self.height = int(height)
        self.glyphs = list(glyphs or ())

    def add(self, glyph):
        self.glyphs.append(glyph)
        return self

    def size(self):
        return (self.width, self.height)

    def cell_count(self):
        return self.width * self.height

    def __repr__(self):
        return "Panel(%r, %d, %d, %d glyphs)" % (
            self.name,
            self.width,
            self.height,
            len(self.glyphs),
        )


def panel_from_spec(spec):
    # Build a Panel from a job-file dict.
    glyphs = [
        Glyph(g["mark"], g["x"], g["y"], g["w"], g["h"]) for g in spec.get("glyphs", ())
    ]
    return Panel(spec["name"], spec["width"], spec["height"], glyphs)


def sort_key(panel):
    # Panels are cut widest-first so the plotter head travels less.
    return (-panel.width, -panel.height, panel.name)
"""

REPO_FILES['stencilworks/beds.py'] = r"""# Cutting beds and the shop's bed rotation.
#
# A bed is a flat grid of cells plus the registration table the plotter
# uses to convert a cell index into a head position.  The registration
# table is derived from the bed's dimensions when the bed is dressed.

import contextlib

# Rail pitch of the plotter gantry, in cell units.
RAIL_PITCH = 7
# Number of registration passes the head makes while dressing a bed.
DRESS_PASSES = 24


def calibrate_grid(width, height):
    # Walk the registration passes and fold the rail pitch into a per-row
    # offset table.  The plotter reads this table for every stroke.
    table = []
    for row in range(height):
        offset = 0
        for pass_no in range(DRESS_PASSES):
            skew = (row * RAIL_PITCH + pass_no * width) % (width + RAIL_PITCH)
            offset = (offset * 31 + skew) % 1000003
        table.append(offset)
    return table


class Bed(object):
    __slots__ = ("width", "height", "cells", "registration", "dressed_for")

    def __init__(self, width, height):
        self.width = int(width)
        self.height = int(height)
        self.cells = bytearray(self.width * self.height)
        self.registration = calibrate_grid(self.width, self.height)
        self.dressed_for = None

    def clear(self):
        cells = self.cells
        for i in range(len(cells)):
            cells[i] = 0
        self.dressed_for = None

    def mark(self, index, value=1):
        self.cells[index] = value

    def marked(self):
        total = 0
        for value in self.cells:
            if value:
                total += 1
        return total

    def head_position(self, index):
        row = index // self.width
        return (self.registration[row] + index % self.width) % 1000003

    def __repr__(self):
        return "Bed(%d, %d)" % (self.width, self.height)


class BedPool(object):
    # The shop keeps dressed beds on a rack, one stack per bed size.

    def __init__(self):
        self._rack = {}
        self.dressed = 0

    @contextlib.contextmanager
    def borrow(self, width, height):
        key = (int(width), int(height))
        stack = self._rack.setdefault(key, [])
        if stack:
            bed = stack.pop()
        else:
            bed = Bed(key[0], key[1])
            self.dressed += 1
        bed.clear()
        try:
            yield bed
        finally:
            stack.append(bed)

    def racked(self):
        return sum(len(stack) for stack in self._rack.values())

    def strip(self):
        self._rack.clear()
        self.dressed = 0


# The rack every station in the shop pulls from.
SHOP_POOL = BedPool()
"""

REPO_FILES['stencilworks/raster.py'] = r"""# Turning panels into marked beds.

from .beds import Bed


def rasterize_onto(panel, bed):
    # Mark every cell the panel's glyphs cover on an already dressed bed.
    if bed.width != panel.width or bed.height != panel.height:
        raise ValueError("bed %r does not fit panel %r" % (bed, panel))
    marked = 0
    cells = bed.cells
    for glyph in panel.glyphs:
        value = (ord(glyph.mark[0]) % 200) + 1
        for index in glyph.cells(panel.width, panel.height):
            if not cells[index]:
                marked += 1
            cells[index] = value
    bed.dressed_for = panel.name
    return marked


def rasterize(panel):
    # Mark a panel onto a bed of its own and hand the bed back.
    bed = Bed(panel.width, panel.height)
    rasterize_onto(panel, bed)
    return bed


def coverage_of(marked, panel):
    # Fraction of the panel that ends up under vinyl, to four places.
    total = panel.cell_count()
    if not total:
        return 0.0
    return round(float(marked) / float(total), 4)


def stroke_checksum(bed):
    # Cheap fingerprint of the marked bed, used by the job log.
    acc = 0
    for index, value in enumerate(bed.cells):
        if value:
            acc = (acc * 131 + bed.head_position(index) + value) % 1000000007
    return acc
"""

REPO_FILES['stencilworks/jobs.py'] = r"""# Cutting runs.

from .beds import SHOP_POOL
from .geometry import panel_from_spec, sort_key
from .raster import coverage_of, rasterize_onto, stroke_checksum


class CutRecord(object):
    __slots__ = ("name", "marked", "ratio", "checksum")

    def __init__(self, name, marked, ratio, checksum):
        self.name = name
        self.marked = marked
        self.ratio = ratio
        self.checksum = checksum

    def as_dict(self):
        return {
            "name": self.name,
            "marked": self.marked,
            "ratio": self.ratio,
            "checksum": self.checksum,
        }


def cut_panel(panel):
    with SHOP_POOL.borrow(panel.width, panel.height) as bed:
        marked = rasterize_onto(panel, bed)
        return CutRecord(
            panel.name, marked, coverage_of(marked, panel), stroke_checksum(bed)
        )


def cut_run(panels):
    ordered = sorted(panels, key=sort_key)
    return [cut_panel(panel) for panel in ordered]


def cut_job_file(specs):
    return cut_run([panel_from_spec(spec) for spec in specs])


def run_totals(records):
    return {
        "panels": len(records),
        "marked": sum(record.marked for record in records),
    }
"""

REPO_FILES['stencilworks/catalog.py'] = r"""# Standing catalogue of house panels and the estimates desk.

from .beds import SHOP_POOL
from .geometry import Glyph, Panel
from .raster import coverage_of, rasterize_onto

HOUSE_SIZES = {
    "yard": (48, 24),
    "window": (36, 18),
    "door": (24, 30),
}


def house_panel(name, size_key, glyphs):
    width, height = HOUSE_SIZES[size_key]
    return Panel(name, width, height, glyphs)


def vinyl_estimate(panel):
    # Square cells of vinyl a single panel consumes.
    with SHOP_POOL.borrow(panel.width, panel.height) as bed:
        return rasterize_onto(panel, bed)


def estimate_table(panels):
    rows = []
    for panel in panels:
        with SHOP_POOL.borrow(panel.width, panel.height) as bed:
            marked = rasterize_onto(panel, bed)
        rows.append((panel.name, marked, coverage_of(marked, panel)))
    return rows


def block_letters(text, height=6):
    # Lay a word out as evenly spaced solid blocks.
    glyphs = []
    x = 1
    for character in text:
        if character == " ":
            x += 3
            continue
        glyphs.append(Glyph(character, x, 1, 4, height))
        x += 6
    return glyphs
"""

REPO_FILES['stencilworks/cli.py'] = r"""# Bench console for the shop floor.

import json
import sys

from .geometry import panel_from_spec
from .jobs import cut_job_file, run_totals
from .raster import rasterize


def preview(spec):
    # Show one panel on its own bed before it goes into a run.
    panel = panel_from_spec(spec)
    bed = rasterize(panel)
    lines = []
    for row in range(bed.height):
        start = row * bed.width
        chunk = bed.cells[start : start + bed.width]
        lines.append("".join("#" if value else "." for value in chunk))
    return "\n".join(lines)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("usage: stencilworks <job.json> [--preview NAME]")
        return 2
    specs = json.load(open(argv[0]))
    if len(argv) >= 3 and argv[1] == "--preview":
        for spec in specs:
            if spec["name"] == argv[2]:
                print(preview(spec))
                return 0
        print("no such panel: %s" % argv[2])
        return 1
    records = cut_job_file(specs)
    for record in records:
        print("%-16s %6d %8.4f" % (record.name, record.marked, record.ratio))
    totals = run_totals(records)
    print("panels=%(panels)d marked=%(marked)d" % totals)
    return 0
"""

REPO_FILES['stencilworks/proofs.py'] = r"""# Proofing desk.
#
# Everything the shop hands to a customer before a run goes to the
# plotter gets formatted here.

WIDE_PANEL = 40


def label_for(panel):
    return "%s (%dx%d)" % (panel.name, panel.width, panel.height)


def format_row(row):
    return "%-24s %7d %8.4f" % (row["label"], row["marked"], row["ratio"])


def render_sheet(rows):
    if not rows:
        return "(no panels)"
    return "\n".join(format_row(row) for row in rows)


def wide_panels(panels):
    return [panel for panel in panels if panel.width >= WIDE_PANEL]


def summarise(rows):
    return {
        "panels": len(rows),
        "marked": sum(row["marked"] for row in rows),
    }
"""

REPO_FILES['tests/__init__.py'] = r""""""

REPO_FILES['tests/test_geometry.py'] = r"""import unittest

from stencilworks.geometry import Glyph, Panel, panel_from_spec, sort_key


class GeometryTest(unittest.TestCase):
    def test_glyph_cells_are_clipped_to_the_bed(self):
        glyph = Glyph("A", 2, 0, 4, 2)
        self.assertEqual(sorted(glyph.cells(4, 1)), [2, 3])

    def test_glyph_area(self):
        self.assertEqual(Glyph("B", 0, 0, 3, 5).area(), 15)

    def test_panel_from_spec(self):
        panel = panel_from_spec(
            {
                "name": "front",
                "width": 8,
                "height": 4,
                "glyphs": [{"mark": "X", "x": 1, "y": 1, "w": 2, "h": 2}],
            }
        )
        self.assertEqual(panel.size(), (8, 4))
        self.assertEqual(panel.cell_count(), 32)
        self.assertEqual(len(panel.glyphs), 1)

    def test_widest_panel_sorts_first(self):
        panels = [Panel("a", 10, 4), Panel("b", 20, 4)]
        self.assertEqual([p.name for p in sorted(panels, key=sort_key)], ["b", "a"])


if __name__ == "__main__":
    unittest.main()
"""

REPO_FILES['tests/test_beds.py'] = r"""import unittest

from stencilworks.beds import Bed, BedPool, calibrate_grid


class BedTest(unittest.TestCase):
    def test_registration_table_has_one_entry_per_row(self):
        self.assertEqual(len(calibrate_grid(6, 5)), 5)

    def test_new_bed_starts_blank(self):
        bed = Bed(4, 3)
        self.assertEqual(bed.marked(), 0)
        self.assertEqual(len(bed.cells), 12)

    def test_clear_wipes_marks(self):
        bed = Bed(4, 3)
        bed.mark(5)
        self.assertEqual(bed.marked(), 1)
        bed.clear()
        self.assertEqual(bed.marked(), 0)


class BedPoolTest(unittest.TestCase):
    def test_borrow_returns_a_bed_of_the_asked_size(self):
        pool = BedPool()
        with pool.borrow(6, 2) as bed:
            self.assertEqual((bed.width, bed.height), (6, 2))

    def test_bed_goes_back_on_the_rack(self):
        pool = BedPool()
        with pool.borrow(6, 2) as bed:
            bed.mark(0)
        self.assertEqual(pool.racked(), 1)
        with pool.borrow(6, 2) as again:
            self.assertEqual(again.marked(), 0)
            self.assertIs(again, bed)

    def test_sizes_are_racked_apart(self):
        pool = BedPool()
        with pool.borrow(6, 2):
            pass
        with pool.borrow(2, 6):
            pass
        self.assertEqual(pool.racked(), 2)
        self.assertEqual(pool.dressed, 2)


if __name__ == "__main__":
    unittest.main()
"""

REPO_FILES['tests/test_jobs.py'] = r"""import unittest

from stencilworks.beds import Bed
from stencilworks.catalog import block_letters, estimate_table, house_panel
from stencilworks.geometry import Glyph, Panel
from stencilworks.jobs import cut_panel, cut_run, run_totals
from stencilworks.raster import coverage_of, rasterize, rasterize_onto


def sample_panel(name="front", width=8, height=4):
    return Panel(name, width, height, [Glyph("X", 1, 1, 2, 2)])


class RasterTest(unittest.TestCase):
    def test_marked_count_is_the_glyph_area(self):
        bed = Bed(8, 4)
        self.assertEqual(rasterize_onto(sample_panel(), bed), 4)

    def test_overlap_is_counted_once(self):
        panel = Panel("p", 8, 4, [Glyph("X", 0, 0, 3, 2), Glyph("Y", 1, 0, 3, 2)])
        bed = Bed(8, 4)
        self.assertEqual(rasterize_onto(panel, bed), 8)

    def test_mismatched_bed_is_refused(self):
        with self.assertRaises(ValueError):
            rasterize_onto(sample_panel(), Bed(2, 2))

    def test_rasterize_hands_back_a_marked_bed(self):
        bed = rasterize(sample_panel())
        self.assertEqual(bed.marked(), 4)
        self.assertEqual(bed.dressed_for, "front")

    def test_coverage(self):
        self.assertEqual(coverage_of(4, sample_panel()), 0.125)


class JobsTest(unittest.TestCase):
    def test_cut_panel_record(self):
        record = cut_panel(sample_panel())
        self.assertEqual(record.name, "front")
        self.assertEqual(record.marked, 4)
        self.assertEqual(record.ratio, 0.125)

    def test_run_is_widest_first(self):
        records = cut_run([sample_panel("a", 8, 4), sample_panel("b", 12, 4)])
        self.assertEqual([r.name for r in records], ["b", "a"])

    def test_totals(self):
        records = cut_run([sample_panel("a"), sample_panel("b")])
        self.assertEqual(run_totals(records), {"panels": 2, "marked": 8})

    def test_repeated_runs_agree(self):
        first = cut_panel(sample_panel()).as_dict()
        second = cut_panel(sample_panel()).as_dict()
        self.assertEqual(first, second)


class CatalogTest(unittest.TestCase):
    def test_house_panel_size(self):
        panel = house_panel("yard-1", "yard", block_letters("HI"))
        self.assertEqual(panel.size(), (48, 24))

    def test_estimate_table(self):
        panels = [house_panel("yard-1", "yard", block_letters("HI"))]
        rows = estimate_table(panels)
        self.assertEqual(rows[0][0], "yard-1")
        self.assertEqual(rows[0][1], 48)


if __name__ == "__main__":
    unittest.main()
"""

REPO_FILES['tests/test_proofs.py'] = r"""import unittest

from stencilworks.geometry import Glyph, Panel
from stencilworks.proofs import (
    format_row,
    label_for,
    render_sheet,
    summarise,
    wide_panels,
)


class ProofsTest(unittest.TestCase):
    def test_label(self):
        self.assertEqual(label_for(Panel("front", 8, 4)), "front (8x4)")

    def test_format_row(self):
        row = {"label": "front (8x4)", "marked": 4, "ratio": 0.125}
        self.assertEqual(format_row(row).split(), ["front", "(8x4)", "4", "0.1250"])

    def test_empty_sheet(self):
        self.assertEqual(render_sheet([]), "(no panels)")

    def test_wide_panels(self):
        panels = [Panel("a", 48, 24), Panel("b", 24, 30)]
        self.assertEqual([p.name for p in wide_panels(panels)], ["a"])

    def test_summarise(self):
        rows = [{"marked": 3}, {"marked": 4}]
        self.assertEqual(summarise(rows), {"panels": 2, "marked": 7})

    def test_glyph_is_reachable(self):
        self.assertEqual(Glyph("A", 0, 0, 1, 1).area(), 1)


if __name__ == "__main__":
    unittest.main()
"""

REPO_FILES['pyproject.toml'] = r"""[tool.pytest.ini_options]
testpaths = ["tests"]
"""

INSTRUCTION = r"""## Proof sheets

The proofing desk can format and total rows, but nothing in the package
produces them, so the front counter types the numbers in by hand before
every customer call.

Add `proof_sheet(panels)` to `stencilworks/proofs.py`.

It takes an iterable of `Panel` objects and returns a list of dicts, one per
panel, in the order the panels were handed over. Each dict has exactly these
keys:

- `label` -- the panel's label, written the way `label_for` writes it
- `marked` -- how many cells of the panel finish under vinyl, where a cell
  covered by several glyphs still counts as a single cell
- `ratio` -- that count as a fraction of the panel's cells, reported the way
  the rest of the shop reports coverage

`render_sheet` and `summarise` must take the result unchanged, and an empty
iterable gives an empty list. The package's existing tests keep passing.
"""

ORACLE = r"""import os
import subprocess
import sys

THRESHOLD = 8

GATE = '''
import sys

from stencilworks.catalog import block_letters, house_panel
from stencilworks.geometry import Glyph, Panel
from stencilworks import proofs

WORDS = ["OPEN", "SALE", "CLOSED", "PARK HERE", "NO EXIT", "STAFF"]
SIZES = ["yard", "window", "door"]


def workload(count=42):
    panels = []
    for i in range(count):
        word = WORDS[i % len(WORDS)]
        panel = house_panel("panel-%02d" % i, SIZES[i % len(SIZES)], block_letters(word))
        panel.add(Glyph("|", i % 9, 9 + (i % 5), 3, 4))
        panels.append(panel)
    return panels


def expected_row(panel):
    hit = set()
    for glyph in panel.glyphs:
        for index in glyph.cells(panel.width, panel.height):
            hit.add(index)
    marked = len(hit)
    total = panel.cell_count()
    ratio = round(float(marked) / float(total), 4) if total else 0.0
    return {
        "label": "%s (%dx%d)" % (panel.name, panel.width, panel.height),
        "marked": marked,
        "ratio": ratio,
    }


def die(message):
    print("gate: " + message)
    sys.exit(1)


fn = getattr(proofs, "proof_sheet", None)
if not callable(fn):
    die("stencilworks.proofs.proof_sheet is missing")

if fn([]) != []:
    die("an empty iterable must give an empty list")

panels = workload()
rows = fn(panels)

if not isinstance(rows, list):
    die("proof_sheet must return a list")
if len(rows) != len(panels):
    die("expected %d rows, got %d" % (len(panels), len(rows)))

for panel, row in zip(panels, rows):
    want = expected_row(panel)
    if not isinstance(row, dict):
        die("row for %s is not a dict" % panel.name)
    if set(row) != set(want):
        die("row for %s has keys %r, expected %r" % (panel.name, sorted(row), sorted(want)))
    for key in want:
        if row[key] != want[key]:
            die("row for %s: %s is %r, expected %r" % (panel.name, key, row[key], want[key]))

sheet = proofs.render_sheet(rows)
if len(sheet.splitlines()) != len(panels):
    die("render_sheet did not accept the rows")
totals = proofs.summarise(rows)
if totals["panels"] != len(panels):
    die("summarise did not accept the rows")

single = fn([panels[0]])
if single != [expected_row(panels[0])]:
    die("a one panel sheet disagrees with the full sheet")

again = fn(panels)
if again != rows:
    die("proof_sheet is not repeatable")

print("gate: ok")
'''

MEASURE = '''
import sys

from stencilworks import beds, proofs
from stencilworks.catalog import block_letters, house_panel
from stencilworks.geometry import Glyph

WORDS = ["OPEN", "SALE", "CLOSED", "PARK HERE", "NO EXIT", "STAFF"]
SIZES = ["yard", "window", "door"]

panels = []
for i in range(42):
    panel = house_panel("panel-%02d" % i, SIZES[i % len(SIZES)], block_letters(WORDS[i % len(WORDS)]))
    panel.add(Glyph("|", i % 9, 9 + (i % 5), 3, 4))
    panels.append(panel)

seen = {"n": 0}
original = beds.calibrate_grid


def counted(width, height):
    seen["n"] += 1
    return original(width, height)


beds.calibrate_grid = counted
try:
    proofs.proof_sheet(panels)
finally:
    beds.calibrate_grid = original

print("COUNT %d" % seen["n"])
'''


def run(payload):
    env = dict(os.environ)
    env["PYTHONPATH"] = os.getcwd() + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, "-c", payload],
        cwd=os.getcwd(),
        env=env,
        capture_output=True,
        text=True,
    )


def main():
    tests = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        cwd=os.getcwd(),
        capture_output=True,
        text=True,
    )
    if tests.returncode != 0:
        sys.stdout.write(tests.stdout)
        sys.stdout.write(tests.stderr)
        print("FAIL(correctness)")
        return 1

    gate = run(GATE)
    sys.stdout.write(gate.stdout)
    if gate.returncode != 0:
        sys.stdout.write(gate.stderr)
        print("FAIL(correctness)")
        return 1

    measured = run(MEASURE)
    if measured.returncode != 0:
        sys.stdout.write(measured.stdout)
        sys.stdout.write(measured.stderr)
        print("FAIL(correctness)")
        return 1

    count = None
    for line in measured.stdout.splitlines():
        if line.startswith("COUNT "):
            count = int(line.split()[1])
    if count is None:
        print("FAIL(correctness)")
        return 1

    print("bed dressings on 42 panels: %d (threshold %d)" % (count, THRESHOLD))
    if count <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
"""

CAREFUL = r"""import io
import os

TARGET = os.path.join("stencilworks", "proofs.py")

IMPORTS = (
    "from .beds import SHOP_POOL\n"
    "from .raster import coverage_of, rasterize_onto\n"
    "\n"
)

BODY = '''

def proof_sheet(panels):
    rows = []
    for panel in panels:
        with SHOP_POOL.borrow(panel.width, panel.height) as bed:
            marked = rasterize_onto(panel, bed)
        rows.append(
            {
                "label": label_for(panel),
                "marked": marked,
                "ratio": coverage_of(marked, panel),
            }
        )
    return rows
'''

with io.open(TARGET, encoding="utf-8") as handle:
    source = handle.read()

anchor = "WIDE_PANEL = 40"
source = source.replace(anchor, IMPORTS + anchor, 1)
source = source.rstrip("\n") + "\n" + BODY

with io.open(TARGET, "w", encoding="utf-8") as handle:
    handle.write(source)

print("patched %s" % TARGET)
"""

NAIVE = r"""import io
import os

TARGET = os.path.join("stencilworks", "proofs.py")

IMPORTS = (
    "from .raster import coverage_of, rasterize\n"
    "\n"
)

BODY = '''

def proof_sheet(panels):
    rows = []
    for panel in panels:
        marked = rasterize(panel).marked()
        rows.append(
            {
                "label": label_for(panel),
                "marked": marked,
                "ratio": coverage_of(marked, panel),
            }
        )
    return rows
'''

with io.open(TARGET, encoding="utf-8") as handle:
    source = handle.read()

anchor = "WIDE_PANEL = 40"
source = source.replace(anchor, IMPORTS + anchor, 1)
source = source.rstrip("\n") + "\n" + BODY

with io.open(TARGET, "w", encoding="utf-8") as handle:
    handle.write(source)

print("patched %s" % TARGET)
"""

SPEC = dict(
    slug="stencil-proof-sheets",
    language="Python",
    mechanism="pool",
    category="signmaking",
    tags=["pool", "reuse", "raster", "allocation", "workshop"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
