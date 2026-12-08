"""Benchmark task: kiln studio profile-book lookups."""

INIT_PY = '''"""kilnhouse -- firing planning for a small ceramics studio."""

from .catalog import Profile, ProfileBook, UnknownGlaze, read_profile_book
from .pieces import Piece
from .studio import Studio

__all__ = [
    "Profile",
    "ProfileBook",
    "UnknownGlaze",
    "read_profile_book",
    "Piece",
    "Studio",
]
'''

CATALOG_PY = '''"""The glaze profile book as it is stored in a studio folder."""

import json
from dataclasses import dataclass
from pathlib import Path

BOOK_NAME = "profiles.json"
DEFAULT_RAMP = 120


class UnknownGlaze(KeyError):
    """Raised when a glaze code is not listed in the profile book."""


@dataclass(frozen=True)
class Profile:
    code: str
    peak_cone: int
    hold_minutes: int
    ramp_c_per_hour: int
    atmosphere: str


class ProfileBook:
    """An immutable view of one studio folder's profile book."""

    def __init__(self, entries, revision):
        self._entries = dict(entries)
        self.revision = revision

    def get(self, code):
        return self._entries.get(code)

    def profile_for(self, code):
        try:
            return self._entries[code]
        except KeyError:
            raise UnknownGlaze(code)

    def codes(self):
        return sorted(self._entries)

    def __len__(self):
        return len(self._entries)

    def __repr__(self):
        return "ProfileBook(revision={0!r}, glazes={1})".format(
            self.revision, len(self._entries)
        )


def _coerce(raw):
    peak_cone = int(raw["peak_cone"])
    hold_minutes = int(raw["hold_minutes"])
    if hold_minutes < 0:
        raise ValueError("hold_minutes must not be negative: " + str(raw.get("code")))
    if peak_cone < -20 or peak_cone > 14:
        raise ValueError("peak_cone out of range: " + str(raw.get("code")))
    return Profile(
        code=str(raw["code"]),
        peak_cone=peak_cone,
        hold_minutes=hold_minutes,
        ramp_c_per_hour=int(raw.get("ramp_c_per_hour", DEFAULT_RAMP)),
        atmosphere=str(raw.get("atmosphere", "oxidation")),
    )


def read_profile_book(root):
    """Build the profile book for the studio folder at *root*."""
    path = Path(root) / BOOK_NAME
    with open(path, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    entries = {}
    for raw in payload.get("profiles", []):
        profile = _coerce(raw)
        entries[profile.code] = profile
    for alias, target in payload.get("aliases", {}).items():
        if target in entries:
            entries[str(alias)] = entries[target]
    return ProfileBook(entries, str(payload.get("revision", "0")))
'''

STUDIO_PY = '''"""The studio handle that planners are handed."""

import json
from pathlib import Path

from . import catalog

KILN_LIST = "kilns.json"


class Studio:
    """One studio folder: its profile book and its kilns."""

    def __init__(self, root):
        self.root = Path(root)
        self._book = None

    def profile_book(self):
        if self._book is None:
            self._book = catalog.read_profile_book(self.root)
        return self._book

    def kiln_names(self):
        path = self.root / KILN_LIST
        if not path.exists():
            return []
        with open(path, "r", encoding="utf-8") as handle:
            return sorted(str(name) for name in json.load(handle))

    def __repr__(self):
        return "Studio({0!r})".format(str(self.root))
'''

PIECES_PY = '''"""Greenware waiting for a firing."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Piece:
    tag: str
    glaze_code: str
    shelf_cm: int = 20


def total_shelf_cm(pieces):
    return sum(piece.shelf_cm for piece in pieces)
'''

PROBE_PY = '''"""Single lookups against a studio folder."""

from .studio import Studio


def profile(root, code):
    """Return the firing profile for a glaze code, or None."""
    return Studio(root).profile_book().get(code)


def hold_minutes(root, code):
    """Hold time in minutes for a glaze code."""
    return Studio(root).profile_book().profile_for(code).hold_minutes


def peak_cone(root, code):
    """Peak cone for a glaze code."""
    return Studio(root).profile_book().profile_for(code).peak_cone


def atmosphere(root, code):
    """Kiln atmosphere for a glaze code."""
    return Studio(root).profile_book().profile_for(code).atmosphere


def known_codes(root):
    """Every glaze code listed in the studio folder."""
    return Studio(root).profile_book().codes()
'''

RACKS_PY = '''"""Sorting greenware onto kiln shelves."""

from collections import defaultdict

SHELF_WIDTH_CM = 60


def plan_rack(studio, pieces):
    """Group piece tags by the peak cone their glaze wants."""
    book = studio.profile_book()
    shelves = defaultdict(list)
    for piece in pieces:
        found = book.get(piece.glaze_code)
        if found is None:
            continue
        shelves[found.peak_cone].append(piece.tag)
    return {cone: sorted(tags) for cone, tags in shelves.items()}


def rack_conflicts(studio, pieces):
    """Tags that ask for a different atmosphere than their shelf settled on."""
    book = studio.profile_book()
    settled = {}
    conflicts = []
    for piece in pieces:
        found = book.get(piece.glaze_code)
        if found is None:
            continue
        first = settled.setdefault(found.peak_cone, found.atmosphere)
        if found.atmosphere != first:
            conflicts.append(piece.tag)
    return sorted(conflicts)


def shelf_count(pieces):
    """How many shelves the pieces need, ignoring their glazes."""
    used = 0
    shelves = 1
    for piece in sorted(pieces, key=lambda item: item.tag):
        if used + piece.shelf_cm > SHELF_WIDTH_CM:
            shelves += 1
            used = 0
        used += piece.shelf_cm
    return shelves
'''

SCHEDULE_PY = '''"""Turning a rack into a firing schedule."""


def firing_schedule(studio, pieces):
    """One segment per peak cone, slowest ramp and longest hold win."""
    book = studio.profile_book()
    segments = {}
    for piece in pieces:
        found = book.get(piece.glaze_code)
        if found is None:
            continue
        ramp, hold = segments.get(found.peak_cone, (10 ** 6, 0))
        segments[found.peak_cone] = (
            min(ramp, found.ramp_c_per_hour),
            max(hold, found.hold_minutes),
        )
    return [
        {"cone": cone, "ramp_c_per_hour": ramp, "hold_minutes": hold}
        for cone, (ramp, hold) in sorted(segments.items())
    ]


def total_minutes(studio, pieces):
    """A rough wall time for the whole firing."""
    minutes = 0
    for segment in firing_schedule(studio, pieces):
        minutes += segment["hold_minutes"]
        minutes += int(60 * 20 / max(segment["ramp_c_per_hour"], 1))
    return minutes
'''

REPORT_PY = '''"""Readable notes about what a glaze does."""

from . import probe


def describe_glaze(root, code):
    found = probe.profile(root, code)
    if found is None:
        return "unknown glaze " + str(code)
    return "{0}: cone {1}, hold {2}m, {3}".format(
        found.code, found.peak_cone, found.hold_minutes, found.atmosphere
    )


def describe_ramp(root, code):
    found = probe.profile(root, code)
    if found is None:
        return "unknown glaze " + str(code)
    return "{0} ramps at {1} C/h".format(found.code, found.ramp_c_per_hour)
'''

SUPPORT_PY = '''"""Shared scaffolding for the kilnhouse tests."""

import json
import os
import shutil
import tempfile

GLAZES = [
    {"code": "ash-01", "peak_cone": 10, "hold_minutes": 20,
     "ramp_c_per_hour": 90, "atmosphere": "reduction"},
    {"code": "celadon-04", "peak_cone": 10, "hold_minutes": 15,
     "ramp_c_per_hour": 110, "atmosphere": "reduction"},
    {"code": "shino-02", "peak_cone": 10, "hold_minutes": 30,
     "ramp_c_per_hour": 80, "atmosphere": "oxidation"},
    {"code": "tenmoku-07", "peak_cone": 6, "hold_minutes": 12,
     "ramp_c_per_hour": 150, "atmosphere": "oxidation"},
    {"code": "matte-white", "peak_cone": 6, "hold_minutes": 25,
     "ramp_c_per_hour": 130, "atmosphere": "oxidation"},
]


def make_studio_folder(revision="2024-a", glazes=None, kilns=("bailey", "skutt")):
    root = tempfile.mkdtemp(prefix="kilnhouse-")
    payload = {
        "revision": revision,
        "profiles": list(glazes if glazes is not None else GLAZES),
        "aliases": {"house-white": "matte-white"},
    }
    with open(os.path.join(root, "profiles.json"), "w", encoding="utf-8") as handle:
        json.dump(payload, handle)
    with open(os.path.join(root, "kilns.json"), "w", encoding="utf-8") as handle:
        json.dump(list(kilns), handle)
    return root


def drop_studio_folder(root):
    shutil.rmtree(root, ignore_errors=True)
'''

TEST_CATALOG_PY = '''import unittest

from kilnhouse import catalog
from kilnhouse.studio import Studio
from tests.support import drop_studio_folder, make_studio_folder


class ProfileBookTest(unittest.TestCase):
    def setUp(self):
        self.root = make_studio_folder()
        self.addCleanup(drop_studio_folder, self.root)

    def test_reads_every_glaze(self):
        book = catalog.read_profile_book(self.root)
        self.assertEqual(len(book), 6)
        self.assertEqual(book.revision, "2024-a")

    def test_alias_points_at_the_same_profile(self):
        book = catalog.read_profile_book(self.root)
        self.assertEqual(book.get("house-white"), book.get("matte-white"))

    def test_unknown_code(self):
        book = catalog.read_profile_book(self.root)
        self.assertIsNone(book.get("nope"))
        with self.assertRaises(catalog.UnknownGlaze):
            book.profile_for("nope")

    def test_rejects_negative_hold(self):
        bad = [{"code": "x", "peak_cone": 6, "hold_minutes": -1}]
        root = make_studio_folder(glazes=bad)
        self.addCleanup(drop_studio_folder, root)
        with self.assertRaises(ValueError):
            catalog.read_profile_book(root)

    def test_studio_lists_kilns(self):
        self.assertEqual(Studio(self.root).kiln_names(), ["bailey", "skutt"])


if __name__ == "__main__":
    unittest.main()
'''

TEST_RACKS_PY = '''import unittest

from kilnhouse import racks, schedule
from kilnhouse.pieces import Piece, total_shelf_cm
from kilnhouse.studio import Studio
from tests.support import drop_studio_folder, make_studio_folder

PIECES = [
    Piece("bowl-1", "ash-01", 22),
    Piece("bowl-2", "celadon-04", 18),
    Piece("plate-1", "shino-02", 30),
    Piece("mug-1", "tenmoku-07", 12),
    Piece("mug-2", "matte-white", 12),
    Piece("vase-1", "not-a-glaze", 25),
]


class RackTest(unittest.TestCase):
    def setUp(self):
        self.root = make_studio_folder()
        self.addCleanup(drop_studio_folder, self.root)
        self.studio = Studio(self.root)

    def test_plan_groups_by_cone(self):
        self.assertEqual(
            racks.plan_rack(self.studio, PIECES),
            {10: ["bowl-1", "bowl-2", "plate-1"], 6: ["mug-1", "mug-2"]},
        )

    def test_conflicts(self):
        self.assertEqual(racks.rack_conflicts(self.studio, PIECES), ["plate-1"])

    def test_shelf_count(self):
        self.assertEqual(racks.shelf_count(PIECES), 3)
        self.assertEqual(total_shelf_cm(PIECES), 119)

    def test_schedule(self):
        self.assertEqual(
            schedule.firing_schedule(self.studio, PIECES),
            [
                {"cone": 6, "ramp_c_per_hour": 130, "hold_minutes": 25},
                {"cone": 10, "ramp_c_per_hour": 80, "hold_minutes": 30},
            ],
        )

    def test_total_minutes(self):
        self.assertEqual(schedule.total_minutes(self.studio, PIECES), 79)


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORT_PY = '''import unittest

from kilnhouse import probe, report
from tests.support import drop_studio_folder, make_studio_folder


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.root = make_studio_folder()
        self.addCleanup(drop_studio_folder, self.root)

    def test_describe_glaze(self):
        self.assertEqual(
            report.describe_glaze(self.root, "ash-01"),
            "ash-01: cone 10, hold 20m, reduction",
        )

    def test_describe_ramp(self):
        self.assertEqual(
            report.describe_ramp(self.root, "shino-02"),
            "shino-02 ramps at 80 C/h",
        )

    def test_describe_unknown(self):
        self.assertEqual(report.describe_glaze(self.root, "zz"), "unknown glaze zz")

    def test_probe_scalars(self):
        self.assertEqual(probe.hold_minutes(self.root, "celadon-04"), 15)
        self.assertEqual(probe.peak_cone(self.root, "tenmoku-07"), 6)
        self.assertEqual(probe.atmosphere(self.root, "ash-01"), "reduction")
        self.assertIn("house-white", probe.known_codes(self.root))


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """## Load notes for a whole kiln load

`kilnhouse.report` can describe one glaze at a time. A studio loading a kiln wants the
same note for every piece going in, in one call.

Add to `kilnhouse/report.py`:

```python
def load_summary(root, pieces):
    ...
```

`root` is a studio folder. `pieces` is a list of `kilnhouse.pieces.Piece`.

Return a list of strings, one per piece, in the order the pieces were given.

- When the piece's `glaze_code` is listed in the studio's profile book, the line is
  `"{tag}: cone {peak_cone}, hold {hold_minutes}m, {atmosphere}"` -- for example
  `"bowl-1: cone 10, hold 20m, reduction"`. Note the line is keyed on the piece's tag,
  not on the glaze code, which is what `describe_glaze` uses.
- When the code is not listed, the line is `"{tag}: unknown glaze {code}"` -- for
  example `"vase-1: unknown glaze not-a-glaze"`.

Aliases resolve exactly as they do everywhere else in the package, and the same piece
tag may repeat inside a single load.

Leave `describe_glaze` and `describe_ramp` as they are.
"""

CAREFUL = '''"""Apply the careful reference: one profile book for the whole load."""

import io
import os

TEXT = """\\"\\"\\"Readable notes about what a glaze does.\\"\\"\\"

from . import probe
from .studio import Studio


def describe_glaze(root, code):
    found = probe.profile(root, code)
    if found is None:
        return "unknown glaze " + str(code)
    return "{0}: cone {1}, hold {2}m, {3}".format(
        found.code, found.peak_cone, found.hold_minutes, found.atmosphere
    )


def describe_ramp(root, code):
    found = probe.profile(root, code)
    if found is None:
        return "unknown glaze " + str(code)
    return "{0} ramps at {1} C/h".format(found.code, found.ramp_c_per_hour)


def load_summary(root, pieces):
    book = Studio(root).profile_book()
    lines = []
    for piece in pieces:
        found = book.get(piece.glaze_code)
        if found is None:
            lines.append("{0}: unknown glaze {1}".format(piece.tag, piece.glaze_code))
            continue
        lines.append(
            "{0}: cone {1}, hold {2}m, {3}".format(
                piece.tag, found.peak_cone, found.hold_minutes, found.atmosphere
            )
        )
    return lines
"""

path = os.path.join("kilnhouse", "report.py")
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(TEXT)
print("patched " + path)
'''

NAIVE = '''"""Apply the naive reference: the existing single-glaze probe, per piece."""

import io
import os

TEXT = """\\"\\"\\"Readable notes about what a glaze does.\\"\\"\\"

from . import probe


def describe_glaze(root, code):
    found = probe.profile(root, code)
    if found is None:
        return "unknown glaze " + str(code)
    return "{0}: cone {1}, hold {2}m, {3}".format(
        found.code, found.peak_cone, found.hold_minutes, found.atmosphere
    )


def describe_ramp(root, code):
    found = probe.profile(root, code)
    if found is None:
        return "unknown glaze " + str(code)
    return "{0} ramps at {1} C/h".format(found.code, found.ramp_c_per_hour)


def load_summary(root, pieces):
    lines = []
    for piece in pieces:
        found = probe.profile(root, piece.glaze_code)
        if found is None:
            lines.append("{0}: unknown glaze {1}".format(piece.tag, piece.glaze_code))
            continue
        lines.append(
            "{0}: cone {1}, hold {2}m, {3}".format(
                piece.tag, found.peak_cone, found.hold_minutes, found.atmosphere
            )
        )
    return lines
"""

path = os.path.join("kilnhouse", "report.py")
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(TEXT)
print("patched " + path)
'''

ORACLE = '''"""Grade kilnhouse.report.load_summary. Run from the repo root."""

import json
import os
import shutil
import subprocess
import sys
import tempfile

THRESHOLD = 3
PIECE_COUNT = 40


def fail(kind, message):
    print(message)
    print("FAIL(" + kind + ")")
    sys.exit(1)


def build_folder(glaze_count):
    root = tempfile.mkdtemp(prefix="kilnhouse-oracle-")
    profiles = []
    for index in range(glaze_count):
        profiles.append(
            {
                "code": "g{0:02d}".format(index),
                "peak_cone": 6 if index % 2 else 10,
                "hold_minutes": 10 + index,
                "ramp_c_per_hour": 80 + index,
                "atmosphere": "reduction" if index % 3 else "oxidation",
            }
        )
    payload = {"revision": "oracle", "profiles": profiles, "aliases": {"house": "g00"}}
    with open(os.path.join(root, "profiles.json"), "w", encoding="utf-8") as handle:
        json.dump(payload, handle)
    return root


proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
    capture_output=True,
    text=True,
)
if proc.returncode != 0:
    fail("correctness", (proc.stdout + proc.stderr)[-3000:])

sys.path.insert(0, os.getcwd())
from kilnhouse import catalog, report  # noqa: E402
from kilnhouse.pieces import Piece  # noqa: E402

if not hasattr(report, "load_summary"):
    fail("correctness", "kilnhouse.report.load_summary is missing")

root = build_folder(6)
try:
    pieces = [
        Piece("bowl-1", "g00", 20),
        Piece("bowl-1", "house", 20),
        Piece("mug-3", "g01", 12),
        Piece("vase-9", "missing-glaze", 30),
        Piece("tile-2", "g05", 8),
    ]
    expected = [
        "bowl-1: cone 10, hold 10m, oxidation",
        "bowl-1: cone 10, hold 10m, oxidation",
        "mug-3: cone 6, hold 11m, reduction",
        "vase-9: unknown glaze missing-glaze",
        "tile-2: cone 6, hold 15m, reduction",
    ]
    try:
        observed = report.load_summary(root, pieces)
    except Exception as error:  # noqa: BLE001
        fail("correctness", "load_summary raised: " + repr(error))
    if list(observed) != expected:
        fail(
            "correctness",
            "expected " + repr(expected) + " got " + repr(observed),
        )
    if report.describe_glaze(root, "g01") != "g01: cone 6, hold 11m, reduction":
        fail("correctness", "describe_glaze changed behaviour")
    if report.describe_ramp(root, "g02") != "g02 ramps at 82 C/h":
        fail("correctness", "describe_ramp changed behaviour")
finally:
    shutil.rmtree(root, ignore_errors=True)

calls = {"n": 0}
original = catalog.read_profile_book


def counted(*args, **kwargs):
    calls["n"] += 1
    return original(*args, **kwargs)


catalog.read_profile_book = counted

work_root = build_folder(12)
try:
    load = [
        Piece("p{0:02d}".format(i), "g{0:02d}".format(i % 12), 10 + (i % 5))
        for i in range(PIECE_COUNT)
    ]
    result = report.load_summary(work_root, load)
finally:
    catalog.read_profile_book = original
    shutil.rmtree(work_root, ignore_errors=True)

if len(result) != PIECE_COUNT:
    fail("correctness", "load_summary returned " + str(len(result)) + " lines")

print("profile book reads: " + str(calls["n"]))
print("threshold: " + str(THRESHOLD))
if calls["n"] <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

SPEC = dict(
    slug="kiln-load-summary",
    language="Python",
    mechanism="cache",
    category="kiln",
    tags=["ceramics", "firing-schedule", "profile-book", "lookup", "reuse"],
    instruction=INSTRUCTION,
    repo_files={
        "kilnhouse/__init__.py": INIT_PY,
        "kilnhouse/catalog.py": CATALOG_PY,
        "kilnhouse/studio.py": STUDIO_PY,
        "kilnhouse/pieces.py": PIECES_PY,
        "kilnhouse/probe.py": PROBE_PY,
        "kilnhouse/racks.py": RACKS_PY,
        "kilnhouse/schedule.py": SCHEDULE_PY,
        "kilnhouse/report.py": REPORT_PY,
        "tests/__init__.py": "",
        "tests/support.py": SUPPORT_PY,
        "tests/test_catalog.py": TEST_CATALOG_PY,
        "tests/test_racks.py": TEST_RACKS_PY,
        "tests/test_report.py": TEST_REPORT_PY,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
