"""Benchmark task: archive vault box manifest.

Forked contract: a mounted shelf reader is a cost paid once and reused through a
pool; every sibling paperwork routine reaches the shared pool; the obvious
implementation of the new manifest routine reaches a scoped single-folio helper
that stands up a fresh pool per folio.
"""

# --------------------------------------------------------------------------
# repository files
# --------------------------------------------------------------------------

INIT_PY = '''\
"""vaultworks -- paperwork and retrieval for a physical document vault."""

from .catalog import Box, Folio, UnknownFolio, box, folio, shelf_of
from .workspace import Workspace, fetch_folio, open_workspace, shared_workspace

__all__ = [
    "Box",
    "Folio",
    "UnknownFolio",
    "Workspace",
    "box",
    "fetch_folio",
    "folio",
    "open_workspace",
    "shared_workspace",
    "shelf_of",
]
'''

CATALOG_PY = '''\
"""The vault inventory: which shelf holds which folio, and which box wants what.

The inventory is fixed paperwork; it is transcribed here from the accession
registers and does not change while the vault is open.
"""

from dataclasses import dataclass


class UnknownFolio(KeyError):
    """Raised when a reference is not in the accession register."""


@dataclass(frozen=True)
class Folio:
    ref: str
    shelf: str
    title: str
    leaves: int
    condition: str


@dataclass(frozen=True)
class Box:
    code: str
    refs: tuple


SHELVES = ("north-a", "north-b", "south-c")

_TITLES = (
    "quarry lease",
    "drainage petition",
    "parish survey",
    "harbour dues",
    "turnpike account",
    "vestry minute",
    "enclosure award",
    "tithe schedule",
    "bridge warrant",
    "market charter",
    "poor rate book",
    "coroner return",
)

_CONDITIONS = ("sound", "sound", "sound", "foxed", "sound", "brittle")


def _build_register():
    register = {}
    for shelf_no, shelf in enumerate(SHELVES):
        prefix = "".join(part[0] for part in shelf.split("-")).upper()
        for seat in range(1, 15):
            ref = "%s-%03d" % (prefix, seat)
            register[ref] = Folio(
                ref=ref,
                shelf=shelf,
                title="%s %d" % (_TITLES[(shelf_no * 5 + seat) % len(_TITLES)], 1700 + seat),
                leaves=6 + ((shelf_no + 1) * seat) % 40,
                condition=_CONDITIONS[(shelf_no + seat) % len(_CONDITIONS)],
            )
    return register


REGISTER = _build_register()


def _build_boxes():
    north_a = [ref for ref in REGISTER if ref.startswith("NA-")]
    north_b = [ref for ref in REGISTER if ref.startswith("NB-")]
    south_c = [ref for ref in REGISTER if ref.startswith("SC-")]
    transfer = []
    for seat in range(12):
        transfer.append(north_a[seat])
        transfer.append(south_c[seat])
        transfer.append(north_b[seat])
    return {
        "T-14": Box(code="T-14", refs=tuple(transfer)),
        "R-02": Box(code="R-02", refs=tuple(north_b[:4])),
        "R-03": Box(code="R-03", refs=tuple(south_c[:3] + north_a[:3])),
    }


BOXES = _build_boxes()


def folio(ref):
    """Return the register entry for `ref`."""
    try:
        return REGISTER[ref]
    except KeyError:
        raise UnknownFolio(ref) from None


def shelf_of(ref):
    """Return the shelf that holds `ref`."""
    return folio(ref).shelf


def folios_on(shelf):
    """Return every register entry seated on `shelf`, in seat order."""
    return tuple(entry for entry in REGISTER.values() if entry.shelf == shelf)


def box(code):
    """Return the box with accession code `code`."""
    try:
        return BOXES[code]
    except KeyError:
        raise UnknownFolio(code) from None
'''

READERS_PY = '''\
"""Shelf readers.

A reader is a trolley wheeled up to one shelf. Mounting it means pulling the
shelf's seat cards, collating them and checking the seat marks against the
register before anything may be read off it. A mounted reader serves any folio
on its own shelf until it is released.
"""

from . import catalog


class ShelfFault(RuntimeError):
    """Raised when a reader is asked for something it cannot serve."""


class Reader:
    def __init__(self, shelf, seats):
        self.shelf = shelf
        self._seats = seats
        self._open = True

    def read(self, ref):
        if not self._open:
            raise ShelfFault("reader for %s has been released" % self.shelf)
        entry = self._seats.get(ref)
        if entry is None:
            raise ShelfFault("%s is not seated on %s" % (ref, self.shelf))
        return {
            "ref": entry.ref,
            "shelf": entry.shelf,
            "title": entry.title,
            "leaves": entry.leaves,
            "condition": entry.condition,
        }

    def release(self):
        self._open = False


def _collate(shelf, entries):
    marks = []
    for entry in entries:
        mark = 0
        for position, letter in enumerate(entry.ref + entry.title + entry.shelf):
            mark = (mark * 131 + ord(letter) + position) % 1000003
        for _ in range(220):
            mark = (mark * 31 + entry.leaves) % 1000003
        marks.append((entry.ref, mark))
    marks.sort()
    if not marks:
        raise ShelfFault("shelf %s is empty" % shelf)
    return marks


def mount_reader(shelf):
    """Wheel up a reader for `shelf` and collate its seat cards."""
    entries = catalog.folios_on(shelf)
    _collate(shelf, entries)
    return Reader(shelf, {entry.ref: entry for entry in entries})


class ReaderPool:
    """Holds the readers that have been wheeled up so far."""

    def __init__(self):
        self._readers = {}

    def lease(self, shelf):
        reader = self._readers.get(shelf)
        if reader is None:
            reader = mount_reader(shelf)
            self._readers[shelf] = reader
        return reader

    def mounted(self):
        return tuple(sorted(self._readers))

    def drain(self):
        for reader in self._readers.values():
            reader.release()
        self._readers.clear()
'''

WORKSPACE_PY = '''\
"""Workspaces.

A workspace is a reading desk with a pool of shelf readers behind it. The vault
keeps one shared desk standing for the day's work; a scoped desk can be opened
where the readers must be put back before the caller returns.
"""

from contextlib import contextmanager

from . import catalog
from .readers import ReaderPool


class Workspace:
    def __init__(self, pool=None):
        self._pool = pool if pool is not None else ReaderPool()

    def fetch(self, ref):
        """Read `ref` off whichever shelf holds it."""
        return self._pool.lease(catalog.shelf_of(ref)).read(ref)

    def shelves_in_use(self):
        return self._pool.mounted()

    def close(self):
        self._pool.drain()


_SHARED = None


def shared_workspace():
    """The desk the vault keeps standing."""
    global _SHARED
    if _SHARED is None:
        _SHARED = Workspace()
    return _SHARED


@contextmanager
def open_workspace():
    """A scoped desk; its readers are put back on the way out."""
    desk = Workspace()
    try:
        yield desk
    finally:
        desk.close()


def fetch_folio(ref):
    """Read one folio off the shelves."""
    with open_workspace() as desk:
        return desk.fetch(ref)
'''

DRAFTING_PY = '''\
"""Paperwork drafted for a box before it leaves the vault."""

from .workspace import fetch_folio, shared_workspace


def _entry(record):
    return {
        "ref": record["ref"],
        "shelf": record["shelf"],
        "title": record["title"],
        "leaves": record["leaves"],
        "condition": record["condition"],
    }


def describe_folio(ref):
    """Return the manifest entry for a single folio."""
    return _entry(fetch_folio(ref))


def draft_condition_report(box):
    """List the folios in `box` that a conservator should look at."""
    desk = shared_workspace()
    flagged = []
    for ref in box.refs:
        record = desk.fetch(ref)
        if record["condition"] != "sound":
            flagged.append(
                {
                    "ref": record["ref"],
                    "condition": record["condition"],
                    "note": "%s (%d leaves)" % (record["title"], record["leaves"]),
                }
            )
    return {"box": box.code, "flagged": flagged}


def draft_transfer_note(box):
    """Summarise `box` for the carrier."""
    desk = shared_workspace()
    leaves = 0
    shelves = []
    for ref in box.refs:
        record = desk.fetch(ref)
        leaves += record["leaves"]
        if record["shelf"] not in shelves:
            shelves.append(record["shelf"])
    return {
        "box": box.code,
        "folios": len(box.refs),
        "leaves": leaves,
        "shelves": tuple(shelves),
    }


def draft_seat_list(box):
    """Return the seat order the porters should pull `box` in."""
    desk = shared_workspace()
    seats = []
    for ref in box.refs:
        record = desk.fetch(ref)
        seats.append((record["shelf"], record["ref"]))
    seats.sort()
    return tuple(seats)
'''

CLI_PY = '''\
"""Counter clerk commands."""

import sys

from . import catalog
from .drafting import describe_folio, draft_condition_report, draft_transfer_note


def _lookup(argv):
    entry = describe_folio(argv[0])
    return "%(ref)s  %(shelf)s  %(title)s  %(leaves)d leaves  %(condition)s" % entry


def _report(argv):
    report = draft_condition_report(catalog.box(argv[0]))
    lines = ["box %s" % report["box"]]
    for row in report["flagged"]:
        lines.append("  %s  %s  %s" % (row["ref"], row["condition"], row["note"]))
    return "\\n".join(lines)


def _note(argv):
    note = draft_transfer_note(catalog.box(argv[0]))
    return "box %(box)s  %(folios)d folios  %(leaves)d leaves" % note


COMMANDS = {"lookup": _lookup, "report": _report, "note": _note}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in COMMANDS:
        print("usage: vaultworks {%s} ARG" % "|".join(sorted(COMMANDS)))
        return 2
    print(COMMANDS[argv[0]](argv[1:]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

TEST_CATALOG_PY = '''\
import unittest

from vaultworks import catalog


class RegisterTests(unittest.TestCase):
    def test_every_folio_sits_on_a_known_shelf(self):
        for entry in catalog.REGISTER.values():
            self.assertIn(entry.shelf, catalog.SHELVES)

    def test_shelf_of_matches_the_register(self):
        self.assertEqual(catalog.shelf_of("NA-001"), "north-a")
        self.assertEqual(catalog.shelf_of("SC-014"), "south-c")

    def test_unknown_reference_is_rejected(self):
        with self.assertRaises(catalog.UnknownFolio):
            catalog.folio("ZZ-999")

    def test_folios_on_returns_only_that_shelf(self):
        seated = catalog.folios_on("north-b")
        self.assertTrue(seated)
        self.assertTrue(all(entry.shelf == "north-b" for entry in seated))

    def test_transfer_box_spans_the_vault(self):
        box = catalog.box("T-14")
        self.assertEqual(len(box.refs), 36)
        self.assertEqual(
            sorted({catalog.shelf_of(ref) for ref in box.refs}), sorted(catalog.SHELVES)
        )


if __name__ == "__main__":
    unittest.main()
'''

TEST_WORKSPACE_PY = '''\
import unittest

from vaultworks import catalog
from vaultworks.readers import ReaderPool, ShelfFault, mount_reader
from vaultworks.workspace import Workspace, fetch_folio, open_workspace, shared_workspace


class ReaderTests(unittest.TestCase):
    def test_reader_serves_its_own_shelf(self):
        reader = mount_reader("north-a")
        self.assertEqual(reader.read("NA-004")["shelf"], "north-a")

    def test_reader_refuses_other_shelves(self):
        reader = mount_reader("north-a")
        with self.assertRaises(ShelfFault):
            reader.read("SC-001")

    def test_released_reader_is_closed(self):
        reader = mount_reader("north-a")
        reader.release()
        with self.assertRaises(ShelfFault):
            reader.read("NA-004")

    def test_pool_hands_back_the_same_reader(self):
        pool = ReaderPool()
        self.assertIs(pool.lease("north-a"), pool.lease("north-a"))
        self.assertEqual(pool.mounted(), ("north-a",))


class WorkspaceTests(unittest.TestCase):
    def test_fetch_matches_the_register(self):
        desk = Workspace()
        entry = catalog.folio("NB-007")
        self.assertEqual(desk.fetch("NB-007")["title"], entry.title)
        self.assertEqual(desk.fetch("NB-007")["leaves"], entry.leaves)

    def test_desk_tracks_the_shelves_it_touched(self):
        desk = Workspace()
        desk.fetch("NA-001")
        desk.fetch("SC-002")
        desk.fetch("NA-003")
        self.assertEqual(desk.shelves_in_use(), ("north-a", "south-c"))

    def test_scoped_desk_puts_readers_back(self):
        with open_workspace() as desk:
            desk.fetch("NA-001")
            held = desk
        self.assertEqual(held.shelves_in_use(), ())

    def test_shared_desk_is_the_same_desk(self):
        self.assertIs(shared_workspace(), shared_workspace())

    def test_fetch_folio_matches_a_desk_fetch(self):
        self.assertEqual(fetch_folio("SC-005"), Workspace().fetch("SC-005"))


if __name__ == "__main__":
    unittest.main()
'''

TEST_DRAFTING_PY = '''\
import unittest

from vaultworks import catalog
from vaultworks.drafting import (
    describe_folio,
    draft_condition_report,
    draft_seat_list,
    draft_transfer_note,
)


class DraftingTests(unittest.TestCase):
    def test_describe_folio_shape(self):
        entry = describe_folio("NA-002")
        self.assertEqual(
            sorted(entry), ["condition", "leaves", "ref", "shelf", "title"]
        )
        self.assertEqual(entry["ref"], "NA-002")

    def test_condition_report_flags_only_unsound_folios(self):
        box = catalog.box("T-14")
        report = draft_condition_report(box)
        self.assertEqual(report["box"], "T-14")
        for row in report["flagged"]:
            self.assertNotEqual(row["condition"], "sound")
        flagged = {row["ref"] for row in report["flagged"]}
        expected = {
            ref for ref in box.refs if catalog.folio(ref).condition != "sound"
        }
        self.assertEqual(flagged, expected)

    def test_transfer_note_totals(self):
        box = catalog.box("R-03")
        note = draft_transfer_note(box)
        self.assertEqual(note["folios"], len(box.refs))
        self.assertEqual(
            note["leaves"], sum(catalog.folio(ref).leaves for ref in box.refs)
        )
        self.assertEqual(note["shelves"], ("south-c", "north-a"))

    def test_seat_list_is_ordered_by_shelf(self):
        seats = draft_seat_list(catalog.box("R-03"))
        self.assertEqual(list(seats), sorted(seats))
        self.assertEqual(len(seats), 6)


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''\
# vaultworks

Retrieval and paperwork for the county record vault.

    python -m vaultworks.cli lookup NA-004
    python -m vaultworks.cli report T-14
    python -m vaultworks.cli note T-14

Run the tests with `python -m unittest discover -s tests -t .`.

Layout:

* `vaultworks/catalog.py` -- the accession register and the box lists
* `vaultworks/readers.py` -- shelf readers and the pool that holds them
* `vaultworks/workspace.py` -- reading desks
* `vaultworks/drafting.py` -- the paperwork drafted for a box
* `vaultworks/cli.py` -- counter clerk commands
'''

REPO_FILES = {
    "vaultworks/__init__.py": INIT_PY,
    "vaultworks/catalog.py": CATALOG_PY,
    "vaultworks/readers.py": READERS_PY,
    "vaultworks/workspace.py": WORKSPACE_PY,
    "vaultworks/drafting.py": DRAFTING_PY,
    "vaultworks/cli.py": CLI_PY,
    "tests/__init__.py": "",
    "tests/test_catalog.py": TEST_CATALOG_PY,
    "tests/test_workspace.py": TEST_WORKSPACE_PY,
    "tests/test_drafting.py": TEST_DRAFTING_PY,
    "README.md": README_MD,
}

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = """\
## Box manifest

When a box leaves the vault the carrier signs for a manifest: one line per
folio, in the order the box lists them, so the receiving repository can check
the box against it on arrival.

`vaultworks.drafting` already drafts the condition report, the transfer note
and the seat list for a box, and it can describe one folio on its own. It
cannot yet draft the manifest.

Add `draft_manifest(box)` to `vaultworks/drafting.py`.

* It takes a `catalog.Box` and returns a `list`.
* The list holds one entry per reference in `box.refs`, in `box.refs` order.
  If a reference appears twice in a box it appears twice in the manifest.
* Each entry is the same mapping `describe_folio` returns for that reference:
  `ref`, `shelf`, `title`, `leaves` and `condition`, read off the shelves
  rather than copied out of the register by hand.
* A box with no references drafts an empty manifest.
* An entry naming a reference that is not seated where the register says it is
  must not be invented; let the shelf's own error surface.

The existing paperwork routines keep working exactly as they do today.
"""

# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

CAREFUL = '''\
import io, os

TARGET = os.path.join("vaultworks", "drafting.py")

ADDITION = """

def draft_manifest(box):
    \\"\\"\\"Draft the carrier's manifest for `box`.\\"\\"\\"
    desk = shared_workspace()
    entries = []
    for ref in box.refs:
        record = desk.fetch(ref)
        entries.append(_entry(record))
    return entries
"""

with io.open(TARGET, "r", encoding="utf-8") as handle:
    source = handle.read()

if "def draft_manifest(" not in source:
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source.rstrip("\\n") + "\\n" + ADDITION)

print("applied careful -> " + TARGET)
'''

NAIVE = '''\
import io, os

TARGET = os.path.join("vaultworks", "drafting.py")

ADDITION = """

def draft_manifest(box):
    \\"\\"\\"Draft the carrier's manifest for `box`.\\"\\"\\"
    return [describe_folio(ref) for ref in box.refs]
"""

with io.open(TARGET, "r", encoding="utf-8") as handle:
    source = handle.read()

if "def draft_manifest(" not in source:
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source.rstrip("\\n") + "\\n" + ADDITION)

print("applied naive -> " + TARGET)
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''"""Grade a candidate `draft_manifest` in the vaultworks repository.

Run with python3 from the repository root.
"""

import subprocess
import sys

THRESHOLD = 8

FUNCTIONAL = r"""
import sys

import vaultworks
from vaultworks import catalog
from vaultworks import drafting
from vaultworks.readers import ShelfFault

FIELDS = ["condition", "leaves", "ref", "shelf", "title"]


def check(condition, message):
    if not condition:
        print("functional failure: " + message)
        sys.exit(1)


check(hasattr(drafting, "draft_manifest"), "drafting.draft_manifest is missing")

box = catalog.box("T-14")
manifest = drafting.draft_manifest(box)

check(isinstance(manifest, list), "manifest is not a list")
check(
    len(manifest) == len(box.refs),
    "manifest has %d entries for %d references" % (len(manifest), len(box.refs)),
)
check(
    [entry["ref"] for entry in manifest] == list(box.refs),
    "manifest is not in box order",
)
for entry, ref in zip(manifest, box.refs):
    seated = catalog.folio(ref)
    check(sorted(entry) == FIELDS, "entry %s has fields %s" % (ref, sorted(entry)))
    check(entry["shelf"] == seated.shelf, "entry %s has the wrong shelf" % ref)
    check(entry["title"] == seated.title, "entry %s has the wrong title" % ref)
    check(entry["leaves"] == seated.leaves, "entry %s has the wrong leaf count" % ref)
    check(
        entry["condition"] == seated.condition, "entry %s has the wrong condition" % ref
    )

small = catalog.box("R-03")
check(
    drafting.draft_manifest(small) == [drafting.describe_folio(r) for r in small.refs],
    "manifest disagrees with describe_folio",
)

repeated = catalog.Box(code="X-01", refs=("NA-001", "NA-001", "SC-002"))
check(
    [e["ref"] for e in drafting.draft_manifest(repeated)]
    == ["NA-001", "NA-001", "SC-002"],
    "repeated references are not repeated in the manifest",
)

check(drafting.draft_manifest(catalog.Box(code="X-02", refs=())) == [], "empty box")

try:
    drafting.draft_manifest(catalog.Box(code="X-03", refs=("ZZ-999",)))
except (catalog.UnknownFolio, ShelfFault, KeyError):
    pass
else:
    print("functional failure: an unseated reference was invented")
    sys.exit(1)

# the paperwork that was already there still drafts the same way
note = drafting.draft_transfer_note(box)
check(note["folios"] == len(box.refs), "transfer note regressed")
check(
    note["leaves"] == sum(catalog.folio(r).leaves for r in box.refs),
    "transfer note leaf total regressed",
)
report = drafting.draft_condition_report(box)
check(
    {row["ref"] for row in report["flagged"]}
    == {r for r in box.refs if catalog.folio(r).condition != "sound"},
    "condition report regressed",
)
seats = drafting.draft_seat_list(catalog.box("R-03"))
check(list(seats) == sorted(seats), "seat list regressed")

print("functional ok")
"""

COUNT = r"""
import vaultworks
from vaultworks import catalog
from vaultworks import drafting
from vaultworks import readers

mounts = []
original = readers.mount_reader


def counted(shelf):
    mounts.append(shelf)
    return original(shelf)


readers.mount_reader = counted

# first use of the workload, on a cold interpreter
drafting.draft_manifest(catalog.box("T-14"))

readers.mount_reader = original
print("MOUNTS=%d" % len(mounts))
"""


def run(source):
    return subprocess.run(
        [sys.executable, "-c", source],
        capture_output=True,
        text=True,
    )


def main():
    suite = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        capture_output=True,
        text=True,
    )
    if suite.returncode != 0:
        sys.stdout.write(suite.stdout)
        sys.stderr.write(suite.stderr)
        print("FAIL(correctness)")
        return 1

    functional = run(FUNCTIONAL)
    if functional.returncode != 0 or "functional ok" not in functional.stdout:
        sys.stdout.write(functional.stdout)
        sys.stderr.write(functional.stderr)
        print("FAIL(correctness)")
        return 1

    counted = run(COUNT)
    if counted.returncode != 0:
        sys.stdout.write(counted.stdout)
        sys.stderr.write(counted.stderr)
        print("FAIL(correctness)")
        return 1

    marker = [
        line for line in counted.stdout.splitlines() if line.startswith("MOUNTS=")
    ]
    if not marker:
        sys.stdout.write(counted.stdout)
        print("FAIL(correctness)")
        return 1

    observed = int(marker[-1].split("=", 1)[1])
    print("readers mounted on first draft_manifest: %d" % observed)
    print("threshold: %d" % THRESHOLD)
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="archive-box-manifest",
    language="Python",
    mechanism="pool",
    category="archive",
    tags=[
        "archive",
        "vault",
        "reader-pool",
        "manifest",
        "paperwork",
        "shelf",
        "reuse",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
