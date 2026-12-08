"""Benchmark task: gantry (stage-lighting patch + cue playback).

Forked contract: a lookup structure folded out of the rig once at patch time and
reused by every consumer; a new feature whose obvious implementation reaches the
same fold through a per-token convenience helper and re-folds it N times.
"""

# --------------------------------------------------------------------------
# repository
# --------------------------------------------------------------------------

INIT_PY = '''"""gantry -- patch a lighting rig and play cues against it."""

from .patch import Fixture, PatchBook, Rig, SlotTables, compile_slots
from .cues import Cue, apply_cue, parse_cue, play
from .targets import resolve_target

__all__ = [
    "Fixture",
    "PatchBook",
    "Rig",
    "SlotTables",
    "compile_slots",
    "Cue",
    "apply_cue",
    "parse_cue",
    "play",
    "resolve_target",
]
'''

NAMING_PY = '''"""Token handling for fixture designations and patch addresses."""

import re

_ADDRESS = re.compile(r"^(\\d+)\\s*/\\s*(\\d+)$")
_NOISE = re.compile(r"[\\s_\\-.]+")


def normalize(designation):
    """Fold a designation into the canonical form the patch tables are keyed by."""
    return _NOISE.sub("", str(designation)).upper()


def parse_address(token):
    """Return (universe, channel) when the token is a patch address, else None."""
    match = _ADDRESS.match(str(token).strip())
    if match is None:
        return None
    return int(match.group(1)), int(match.group(2))


def describe(fixture):
    """Human-readable one-liner for a fixture."""
    return "{0} @ {1}/{2}".format(
        fixture.designation, fixture.universe, fixture.channel
    )
'''

PATCH_PY = '''"""The rig description and the slot tables a show is played against."""

from dataclasses import dataclass, field

from . import naming


@dataclass(frozen=True)
class Fixture:
    designation: str
    universe: int
    channel: int
    footprint: int = 1
    kind: str = "generic"


@dataclass
class Rig:
    fixtures: list = field(default_factory=list)

    def add(self, fixture):
        self.fixtures.append(fixture)
        return self

    def __len__(self):
        return len(self.fixtures)

    def __iter__(self):
        return iter(self.fixtures)


@dataclass(frozen=True)
class SlotTables:
    by_label: dict
    by_address: dict


def compile_slots(rig):
    """Fold a rig into slot tables keyed by canonical label and by address."""
    by_label = {}
    by_address = {}
    for slot, fixture in enumerate(rig.fixtures):
        by_label[naming.normalize(fixture.designation)] = slot
        for offset in range(fixture.footprint):
            by_address[(fixture.universe, fixture.channel + offset)] = slot
    return SlotTables(by_label, by_address)


class PatchBook:
    """A patched rig, ready for cue playback."""

    def __init__(self, rig):
        self.rig = rig
        self._tables = compile_slots(rig)

    def slot_of(self, label):
        return self._tables.by_label.get(label)

    def slot_at(self, universe, channel):
        return self._tables.by_address.get((universe, channel))

    def designation_of(self, slot):
        return self.rig.fixtures[slot].designation

    def blank_state(self):
        return [0] * len(self.rig)

    def __len__(self):
        return len(self.rig)
'''

TARGETS_PY = '''"""Resolution of operator-facing target tokens."""

from . import naming, patch


def resolve_target(rig, token):
    """Slot addressed by a token, which may be a designation or an address."""
    tables = patch.compile_slots(rig)
    address = naming.parse_address(token)
    if address is not None:
        return tables.by_address.get(address)
    return tables.by_label.get(naming.normalize(token))
'''

CUES_PY = '''"""Cue documents and their playback onto a level state."""

from dataclasses import dataclass, field

from . import naming


@dataclass
class Cue:
    ident: str
    levels: dict = field(default_factory=dict)
    fade: float = 3.0


def parse_cue(document):
    """Build a Cue from a plain cue document."""
    return Cue(
        ident=str(document["id"]),
        levels=dict(document.get("levels", {})),
        fade=float(document.get("fade", 3.0)),
    )


def apply_cue(book, cue, state):
    """Return the level state produced by playing cue on top of state."""
    result = list(state)
    for designation, level in cue.levels.items():
        slot = book.slot_of(naming.normalize(designation))
        if slot is None:
            continue
        result[slot] = int(level)
    return result


def play(book, documents, state=None):
    """Play a sequence of cue documents in order and return the final state."""
    current = list(state) if state is not None else book.blank_state()
    for document in documents:
        current = apply_cue(book, parse_cue(document), current)
    return current
'''

CHECKS_PY = '''"""Pre-show checks over a cue stack."""

from . import naming
from .cues import parse_cue


def unpatched_designations(book, document):
    """Designations a cue document names that the book has no fixture for."""
    cue = parse_cue(document)
    missing = []
    for designation in cue.levels:
        if book.slot_of(naming.normalize(designation)) is None:
            missing.append(designation)
    return missing


def dark_slots(book, state):
    """Designations of every fixture sitting at zero."""
    dark = []
    for slot, level in enumerate(state):
        if level == 0:
            dark.append(book.designation_of(slot))
    return dark
'''

CONSOLE_PY = '''"""Operator-facing helpers over a patched rig."""

from . import naming
from .patch import PatchBook
from .targets import resolve_target


def load(rig):
    """Patch a rig for playback."""
    return PatchBook(rig)


def inspect(book, token, state):
    """Report on the single token an operator typed at the console."""
    slot = resolve_target(book.rig, token)
    if slot is None:
        return None
    return {
        "designation": book.designation_of(slot),
        "level": state[slot],
        "where": naming.describe(book.rig.fixtures[slot]),
    }


def level_sheet(book, state, designations):
    """Level readings for a run of designations, skipping anything unpatched."""
    rows = []
    for designation in designations:
        slot = book.slot_of(naming.normalize(designation))
        if slot is None:
            continue
        rows.append((designation, state[slot]))
    return rows


def highest(book, state, count=3):
    """The count brightest fixtures, brightest first."""
    ranked = sorted(range(len(state)), key=lambda slot: -state[slot])
    return [(book.designation_of(slot), state[slot]) for slot in ranked[:count]]
'''

TESTS_PY = '''import unittest

from gantry import checks, console, cues, naming, patch


def demo_rig():
    rig = patch.Rig()
    rig.add(patch.Fixture("FOH-1", 1, 1))
    rig.add(patch.Fixture("FOH-2", 1, 2))
    rig.add(patch.Fixture("BOOM_3", 1, 10, footprint=4, kind="mover"))
    rig.add(patch.Fixture("CYC 4", 2, 1, footprint=3))
    return rig


class NamingTests(unittest.TestCase):
    def test_normalize_folds_separators_and_case(self):
        self.assertEqual(naming.normalize("foh 1"), "FOH1")
        self.assertEqual(naming.normalize("BOOM_3"), "BOOM3")
        self.assertEqual(naming.normalize("cyc-4"), "CYC4")

    def test_parse_address(self):
        self.assertEqual(naming.parse_address("1/12"), (1, 12))
        self.assertEqual(naming.parse_address(" 2 / 3 "), (2, 3))
        self.assertIsNone(naming.parse_address("FOH-1"))
        self.assertIsNone(naming.parse_address("1/2/3"))


class PatchTests(unittest.TestCase):
    def setUp(self):
        self.book = patch.PatchBook(demo_rig())

    def test_labels_resolve(self):
        self.assertEqual(self.book.slot_of("FOH1"), 0)
        self.assertEqual(self.book.slot_of("BOOM3"), 2)
        self.assertIsNone(self.book.slot_of("NOPE"))

    def test_footprint_covers_every_address(self):
        self.assertEqual(self.book.slot_at(1, 10), 2)
        self.assertEqual(self.book.slot_at(1, 13), 2)
        self.assertIsNone(self.book.slot_at(1, 14))
        self.assertEqual(self.book.slot_at(2, 3), 3)

    def test_blank_state(self):
        self.assertEqual(self.book.blank_state(), [0, 0, 0, 0])


class TargetTests(unittest.TestCase):
    def test_designation_or_address(self):
        rig = demo_rig()
        from gantry.targets import resolve_target

        self.assertEqual(resolve_target(rig, "foh 2"), 1)
        self.assertEqual(resolve_target(rig, "1/11"), 2)
        self.assertIsNone(resolve_target(rig, "9/9"))


class CueTests(unittest.TestCase):
    def setUp(self):
        self.book = patch.PatchBook(demo_rig())

    def test_apply_cue_writes_levels(self):
        cue = cues.parse_cue({"id": "7", "levels": {"foh 1": 80, "cyc-4": 45}})
        self.assertEqual(cue.ident, "7")
        self.assertEqual(cue.fade, 3.0)
        state = cues.apply_cue(self.book, cue, self.book.blank_state())
        self.assertEqual(state, [80, 0, 0, 45])

    def test_unknown_designations_are_skipped(self):
        cue = cues.parse_cue({"id": "8", "levels": {"ghost": 10, "FOH2": 20}})
        state = cues.apply_cue(self.book, cue, self.book.blank_state())
        self.assertEqual(state, [0, 20, 0, 0])

    def test_play_runs_documents_in_order(self):
        state = cues.play(
            self.book,
            [
                {"id": "1", "levels": {"FOH-1": 50, "FOH-2": 50}},
                {"id": "2", "levels": {"FOH-1": 90}, "fade": 1.5},
            ],
        )
        self.assertEqual(state, [90, 50, 0, 0])


class ConsoleTests(unittest.TestCase):
    def setUp(self):
        self.book = console.load(demo_rig())
        self.state = [10, 20, 30, 40]

    def test_inspect_by_designation_and_address(self):
        self.assertEqual(
            console.inspect(self.book, "boom 3", self.state)["designation"], "BOOM_3"
        )
        self.assertEqual(console.inspect(self.book, "2/2", self.state)["level"], 40)
        self.assertIsNone(console.inspect(self.book, "7/7", self.state))

    def test_level_sheet_skips_unpatched(self):
        rows = console.level_sheet(self.book, self.state, ["FOH-1", "nope", "CYC4"])
        self.assertEqual(rows, [("FOH-1", 10), ("CYC4", 40)])

    def test_highest(self):
        self.assertEqual(console.highest(self.book, self.state, 2)[0], ("CYC 4", 40))


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.book = patch.PatchBook(demo_rig())

    def test_unpatched_designations(self):
        missing = checks.unpatched_designations(
            self.book, {"id": "3", "levels": {"FOH-1": 10, "ghost": 5}}
        )
        self.assertEqual(missing, ["ghost"])

    def test_dark_slots(self):
        self.assertEqual(
            checks.dark_slots(self.book, [0, 5, 0, 7]), ["FOH-1", "BOOM_3"]
        )


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# gantry

A small console library: patch a lighting rig, then play cue documents against it.

```python
from gantry import Fixture, Rig, PatchBook, play

rig = Rig().add(Fixture("FOH-1", 1, 1)).add(Fixture("CYC 4", 2, 1, footprint=3))
book = PatchBook(rig)
state = play(book, [{"id": "1", "levels": {"foh 1": 80}}])
```

Designations are matched loosely -- case, spaces, dashes and underscores are
folded away, so `foh 1`, `FOH-1` and `FOH_1` all name the same fixture.

Layout:

* `gantry/naming.py` -- designation folding and address parsing
* `gantry/patch.py` -- fixtures, rigs and the slot tables
* `gantry/targets.py` -- console token resolution
* `gantry/cues.py` -- cue documents and playback
* `gantry/checks.py` -- pre-show checks
* `gantry/console.py` -- operator-facing helpers

Run the tests with `python3 -m unittest discover -s tests`.
'''

REPO_FILES = {
    "README.md": README_MD,
    "gantry/__init__.py": INIT_PY,
    "gantry/naming.py": NAMING_PY,
    "gantry/patch.py": PATCH_PY,
    "gantry/targets.py": TARGETS_PY,
    "gantry/cues.py": CUES_PY,
    "gantry/checks.py": CHECKS_PY,
    "gantry/console.py": CONSOLE_PY,
    "tests/test_gantry.py": TESTS_PY,
}

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = '''## Inhibit lists on cues

Cue documents currently carry `id`, `levels` and `fade`. Designers have asked for
one more key so a single cue can be reused across venues without editing its
level list:

```json
{
  "id": "12",
  "fade": 4,
  "levels": {"FOH-1": 80, "FOH-2": 80, "BOOM_3": 60, "cyc 4": 45},
  "inhibits": ["FOH-2", "1/11"]
}
```

`inhibits` is a list of **target tokens**. A target token is written the way an
operator types one at the console: either a fixture designation (folded the same
loose way `levels` keys already are) or a `universe/channel` patch address, which
names whichever fixture occupies that address.

Behaviour to add in `gantry/cues.py`:

* `parse_cue` carries the document's `inhibits` entries onto the `Cue` it builds,
  in document order. A document with no `inhibits` key gives an empty list.
* `apply_cue` leaves every inhibited fixture at the level it already holds in the
  incoming state -- the cue's own `levels` entry for that fixture is not written.
  Everything not inhibited behaves exactly as it does today.
* A token that names no patched fixture is ignored.
* Inhibition is per-cue: it applies only while that cue is being played, and
  `play` keeps stepping through the rest of the stack unchanged.

Round trip for the document above, against a rig where `FOH-2` sits at `1/2` and
`BOOM_3` is a four-channel fixture starting at `1/10`, played on top of the state
`[10, 20, 30, 40]`: the result is `[80, 20, 30, 45]`.
'''

# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

_CUES_HEAD = '''"""Cue documents and their playback onto a level state."""

from dataclasses import dataclass, field

from . import naming
'''

_CUES_TAIL = '''

@dataclass
class Cue:
    ident: str
    levels: dict = field(default_factory=dict)
    inhibits: list = field(default_factory=list)
    fade: float = 3.0


def parse_cue(document):
    """Build a Cue from a plain cue document."""
    return Cue(
        ident=str(document["id"]),
        levels=dict(document.get("levels", {})),
        inhibits=list(document.get("inhibits", ())),
        fade=float(document.get("fade", 3.0)),
    )


def apply_cue(book, cue, state):
    """Return the level state produced by playing cue on top of state."""
    result = list(state)
    held = set()
    for token in cue.inhibits:
        slot = _inhibited_slot(book, token)
        if slot is not None:
            held.add(slot)
    for designation, level in cue.levels.items():
        slot = book.slot_of(naming.normalize(designation))
        if slot is None or slot in held:
            continue
        result[slot] = int(level)
    return result


def play(book, documents, state=None):
    """Play a sequence of cue documents in order and return the final state."""
    current = list(state) if state is not None else book.blank_state()
    for document in documents:
        current = apply_cue(book, parse_cue(document), current)
    return current
'''

CAREFUL_CUES = _CUES_HEAD + '''

def _inhibited_slot(book, token):
    """Slot named by an inhibit token, or None."""
    address = naming.parse_address(token)
    if address is None:
        return book.slot_of(naming.normalize(token))
    universe, channel = address
    return book.slot_at(universe, channel)

''' + _CUES_TAIL

NAIVE_CUES = _CUES_HEAD + '''from .targets import resolve_target


def _inhibited_slot(book, token):
    """Slot named by an inhibit token, or None."""
    return resolve_target(book.rig, token)

''' + _CUES_TAIL

_APPLY_TEMPLATE = '''import io, os, sys

NEW = {payload!r}

path = os.path.join("gantry", "cues.py")
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(NEW)
sys.stdout.write("rewrote " + path + "\\n")
'''

CAREFUL = _APPLY_TEMPLATE.format(payload=CAREFUL_CUES)
NAIVE = _APPLY_TEMPLATE.format(payload=NAIVE_CUES)

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''"""Grader for the inhibit-list feature. Run with python3 from the repo root."""

import subprocess
import sys

THRESHOLD = 3


def fail(kind, why):
    print("reason: " + why)
    print("FAIL(" + kind + ")")
    sys.exit(1)


def main():
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout).strip().splitlines()[-12:]
        fail("correctness", "existing tests fail: " + " | ".join(tail))

    sys.path.insert(0, ".")
    try:
        from gantry import console, cues, patch
        from gantry import patch as patch_mod
    except Exception as exc:
        fail("correctness", "import failed: %r" % (exc,))

    # ---- functional gate -------------------------------------------------
    def demo_rig():
        rig = patch.Rig()
        rig.add(patch.Fixture("FOH-1", 1, 1))
        rig.add(patch.Fixture("FOH-2", 1, 2))
        rig.add(patch.Fixture("BOOM_3", 1, 10, footprint=4))
        rig.add(patch.Fixture("CYC 4", 2, 1, footprint=3))
        return rig

    book = patch.PatchBook(demo_rig())
    start = [10, 20, 30, 40]

    doc = {
        "id": "12",
        "fade": 4,
        "levels": {"FOH-1": 80, "FOH-2": 80, "BOOM_3": 60, "cyc 4": 45},
        "inhibits": ["FOH-2", "1/11"],
    }
    try:
        cue = cues.parse_cue(doc)
    except Exception as exc:
        fail("correctness", "parse_cue raised on an inhibits document: %r" % (exc,))
    if list(getattr(cue, "inhibits", [])) != ["FOH-2", "1/11"]:
        fail("correctness", "parse_cue did not carry inhibits in document order")
    if cue.fade != 4.0 or cue.ident != "12":
        fail("correctness", "parse_cue mangled the existing cue fields")

    got = cues.apply_cue(book, cue, start)
    if list(got) != [80, 20, 30, 45]:
        fail("correctness", "apply_cue with inhibits gave %r, want [80, 20, 30, 45]" % (got,))
    if list(start) != [10, 20, 30, 40]:
        fail("correctness", "apply_cue mutated the incoming state")

    plain = cues.apply_cue(book, cues.parse_cue({"id": "13", "levels": doc["levels"]}), start)
    if list(plain) != [80, 80, 60, 45]:
        fail("correctness", "a cue without inhibits changed behaviour: %r" % (plain,))

    unknown = cues.apply_cue(
        book,
        cues.parse_cue({"id": "14", "levels": {"FOH-1": 55}, "inhibits": ["ghost", "9/9"]}),
        start,
    )
    if list(unknown) != [55, 20, 30, 40]:
        fail("correctness", "unmatched inhibit tokens were not ignored: %r" % (unknown,))

    stacked = cues.play(
        book,
        [
            {"id": "1", "levels": {"FOH-1": 50, "FOH-2": 50, "cyc-4": 50}},
            {"id": "2", "levels": {"FOH-1": 90, "FOH-2": 90}, "inhibits": ["foh 1"]},
            {"id": "3", "levels": {"FOH-1": 30}},
        ],
    )
    if list(stacked) != [30, 90, 0, 50]:
        fail("correctness", "inhibition leaked across the cue stack: %r" % (stacked,))

    addr_only = cues.apply_cue(
        book,
        cues.parse_cue({"id": "15", "levels": {"BOOM_3": 99}, "inhibits": ["1/13"]}),
        start,
    )
    if list(addr_only) != [10, 20, 30, 40]:
        fail("correctness", "an address inside a footprint did not inhibit: %r" % (addr_only,))

    sheet = console.level_sheet(book, start, ["FOH-1", "nope"])
    if sheet != [("FOH-1", 10)]:
        fail("correctness", "console helpers stopped working: %r" % (sheet,))

    # ---- instrumentation -------------------------------------------------
    calls = {"n": 0}
    original = patch_mod.compile_slots

    def counted(rig):
        calls["n"] += 1
        return original(rig)

    patch_mod.compile_slots = counted
    try:
        big = patch.Rig()
        for i in range(500):
            big.add(patch.Fixture("SPOT-%d" % i, 1 + i // 100, 1 + 5 * (i % 100), footprint=4))

        levels = {}
        for i in range(0, 500, 2):
            levels["spot %d" % i] = 40 + (i % 50)
        tokens = []
        for i in range(1, 300, 2):
            tokens.append("SPOT_%d" % i if i % 4 == 1 else "%d/%d" % (1 + i // 100, 1 + 5 * (i % 100)))

        show_book = patch.PatchBook(big)
        final = cues.play(
            show_book,
            [{"id": "load", "levels": levels, "inhibits": tokens}],
            [7] * len(big),
        )
    finally:
        patch_mod.compile_slots = original

    observed = calls["n"]
    print("compile_slots calls on the first show: %d (threshold %d)" % (observed, THRESHOLD))

    if final[0] != 40 or final[1] != 7:
        fail("correctness", "workload playback produced the wrong state")

    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
'''

# --------------------------------------------------------------------------
# spec
# --------------------------------------------------------------------------

SPEC = dict(
    slug="lighting-cue-inhibit-lists",
    language="Python",
    mechanism="index",
    category="lighting",
    tags=["patch", "cues", "lookup-tables", "playback", "stagecraft"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
