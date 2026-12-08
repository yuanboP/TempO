"""Benchmark task: quarto (bookbinding / fold-seal domain).

Forked contract: a cost paid once and reused (a per-gathering fold seal held in a
Press's seal table), a consumer that reaches the reused path, and a plausible
feature whose obvious implementation reaches the seal through a single-gathering
convenience helper that builds a fresh Press each time.
"""

# --------------------------------------------------------------------------
# repository files (PRE-change)
# --------------------------------------------------------------------------

_INIT = r'''"""quarto -- fold-seal bookkeeping for hand-bound volumes."""

from .model import Leaf, Gathering, Volume
from .seal import fold_seal
from .press import Press
from .registry import gathering_ids, leaves_of, seal_of
from .collation import collate, divergent, signature_index
from .report import binding_report
from .stamps import Stamp, mark_for, stamp_text
from .errors import UnknownGathering

__all__ = [
    "Leaf",
    "Gathering",
    "Volume",
    "fold_seal",
    "Press",
    "gathering_ids",
    "leaves_of",
    "seal_of",
    "collate",
    "divergent",
    "signature_index",
    "binding_report",
    "Stamp",
    "mark_for",
    "stamp_text",
    "UnknownGathering",
]
'''

_ERRORS = r'''"""Exceptions raised by quarto."""


class QuartoError(Exception):
    """Base class for every error this package raises."""


class UnknownGathering(QuartoError):
    """Raised when a gathering id is not present in a volume."""

    def __init__(self, gathering_id):
        super().__init__("no gathering %r in this volume" % (gathering_id,))
        self.gathering_id = gathering_id
'''

_MODEL = r'''"""The pieces a bound volume is made of.

A volume is a sequence of gatherings.  A gathering is a folded sheet carrying a
handful of leaves, each leaf holding the impression that was pulled for it on
the press.
"""

from dataclasses import dataclass
from typing import Tuple

from .errors import UnknownGathering


@dataclass(frozen=True)
class Leaf:
    """One leaf of a gathering."""

    leaf_id: str
    gathering_id: str
    position: int
    impression: bytes

    def recto(self):
        """True when this leaf shows its right-hand face first."""
        return self.position % 2 == 0


@dataclass(frozen=True)
class Gathering:
    """A folded sheet and the leaves cut from it."""

    gathering_id: str
    leaves: Tuple[Leaf, ...]

    def in_fold_order(self):
        """The leaves of this gathering, ordered as they fall in the fold."""
        return tuple(sorted(self.leaves, key=lambda leaf: leaf.position))

    def impressions(self):
        """The impression pulled for every leaf, in fold order."""
        return [leaf.impression for leaf in self.in_fold_order()]

    def sheet_count(self):
        """How many sheets were folded to make this gathering."""
        return max(1, (len(self.leaves) + 3) // 4)


@dataclass(frozen=True)
class Volume:
    """A whole bound volume."""

    title: str
    gatherings: Tuple[Gathering, ...]

    def gathering(self, gathering_id):
        """The gathering with *gathering_id*."""
        for gathering in self.gatherings:
            if gathering.gathering_id == gathering_id:
                return gathering
        raise UnknownGathering(gathering_id)

    def leaves(self):
        """Every leaf of the volume, gathering by gathering, in fold order."""
        out = []
        for gathering in sorted(self.gatherings, key=lambda g: g.gathering_id):
            out.extend(gathering.in_fold_order())
        return out

    def leaf_count(self):
        return sum(len(gathering.leaves) for gathering in self.gatherings)
'''

_SEAL = r'''"""Folding a gathering down to a seal."""

import hashlib

FOLD_MARKER = b"\x1e"


def fold_seal(gathering):
    """The fold seal of *gathering* as a hex string.

    The seal folds the gathering id together with the impression of every leaf,
    taken in fold order, so that a reordered or re-pulled gathering seals to a
    different value.
    """
    folder = hashlib.sha256()
    folder.update(gathering.gathering_id.encode("utf-8"))
    for impression in gathering.impressions():
        folder.update(FOLD_MARKER)
        folder.update(hashlib.sha256(impression).digest())
    return folder.hexdigest()


def short_seal(seal):
    """The twelve leading characters of a seal, as printed on a colophon."""
    return seal[:12]
'''

_PRESS = r'''"""The press a volume is worked on."""

from . import seal as _seal


class Press:
    """A working press held over one volume.

    The press answers for the fold seal of any gathering of the volume it was
    opened on, and keeps a seal table of what it has already answered.
    """

    def __init__(self, volume):
        self.volume = volume
        self._seals = {}

    def seal(self, gathering_id):
        """The fold seal of the gathering with *gathering_id*."""
        answer = self._seals.get(gathering_id)
        if answer is None:
            answer = _seal.fold_seal(self.volume.gathering(gathering_id))
            self._seals[gathering_id] = answer
        return answer

    def sealed(self):
        """The gathering ids this press has already answered for."""
        return sorted(self._seals)

    def clear(self):
        """Empty the seal table."""
        self._seals.clear()
'''

_REGISTRY = r'''"""Small lookups over a volume."""

from .press import Press


def gathering_ids(volume):
    """Every gathering id of *volume*, in order."""
    return sorted(gathering.gathering_id for gathering in volume.gatherings)


def leaves_of(volume, gathering_id):
    """The leaves of one gathering of *volume*, in fold order."""
    return volume.gathering(gathering_id).in_fold_order()


def seal_of(volume, gathering_id):
    """The fold seal of one gathering of *volume*."""
    return Press(volume).seal(gathering_id)
'''

_COLLATION = r'''"""Collating a volume against what the binder expected."""

from .press import Press
from .registry import gathering_ids


def collate(volume):
    """A mapping of gathering id to fold seal for the whole volume."""
    press = Press(volume)
    sealed = {}
    for gathering_id in gathering_ids(volume):
        sealed[gathering_id] = press.seal(gathering_id)
    return sealed


def divergent(volume, expected):
    """The gathering ids of *volume* whose seal differs from *expected*."""
    press = Press(volume)
    out = []
    for gathering_id in sorted(expected):
        if press.seal(gathering_id) != expected[gathering_id]:
            out.append(gathering_id)
    return out


def signature_index(volume):
    """Gathering ids grouped by the first two characters of their seal."""
    press = Press(volume)
    index = {}
    for gathering_id in gathering_ids(volume):
        head = press.seal(gathering_id)[:2]
        index.setdefault(head, []).append(gathering_id)
    return index
'''

_REPORT = r'''"""Human readable reports about a bound volume."""

from .press import Press
from .registry import gathering_ids
from .seal import short_seal


def binding_report(volume):
    """A line per gathering describing how the volume was bound."""
    press = Press(volume)
    lines = ["volume: %s" % volume.title]
    for gathering_id in gathering_ids(volume):
        gathering = volume.gathering(gathering_id)
        lines.append(
            "  %s  leaves=%d sheets=%d seal=%s"
            % (
                gathering_id,
                len(gathering.leaves),
                gathering.sheet_count(),
                short_seal(press.seal(gathering_id)),
            )
        )
    return "\n".join(lines)
'''

_STAMPS = r'''"""Stamps pressed into the tail margin of a leaf."""

from dataclasses import dataclass

from .registry import seal_of
from .seal import short_seal


@dataclass(frozen=True)
class Stamp:
    """A provenance stamp for one leaf."""

    leaf_id: str
    gathering_id: str
    seal: str
    mark: str


def mark_for(leaf, seal):
    """The mark pressed into *leaf* for a gathering sealed as *seal*."""
    return "%s-%03d" % (seal[:8], leaf.position)


def stamp_text(volume, gathering_id):
    """The colophon line for one gathering of *volume*."""
    return "%s %s" % (gathering_id, short_seal(seal_of(volume, gathering_id)))
'''

_TESTS = r'''"""Tests for quarto."""

import unittest

from quarto import (
    Gathering,
    Leaf,
    Press,
    Volume,
    binding_report,
    collate,
    divergent,
    fold_seal,
    gathering_ids,
    leaves_of,
    mark_for,
    seal_of,
    signature_index,
    stamp_text,
)
from quarto.errors import UnknownGathering


def build_volume(titles=("aa", "bb", "cc"), per=4):
    gatherings = []
    for gathering_id in titles:
        leaves = tuple(
            Leaf(
                leaf_id="%s-%d" % (gathering_id, position),
                gathering_id=gathering_id,
                position=position,
                impression=("%s/%d" % (gathering_id, position)).encode("utf-8"),
            )
            for position in range(per)
        )
        gatherings.append(Gathering(gathering_id=gathering_id, leaves=leaves))
    return Volume(title="test volume", gatherings=tuple(gatherings))


class ModelTests(unittest.TestCase):
    def test_fold_order(self):
        volume = build_volume()
        gathering = volume.gathering("bb")
        self.assertEqual(
            [leaf.position for leaf in gathering.in_fold_order()], [0, 1, 2, 3]
        )

    def test_unknown_gathering(self):
        volume = build_volume()
        with self.assertRaises(UnknownGathering):
            volume.gathering("zz")

    def test_leaves_spans_the_volume(self):
        volume = build_volume()
        self.assertEqual(len(volume.leaves()), 12)
        self.assertEqual(volume.leaves()[0].leaf_id, "aa-0")
        self.assertEqual(volume.leaves()[-1].leaf_id, "cc-3")

    def test_recto(self):
        volume = build_volume()
        self.assertTrue(volume.leaves()[0].recto())
        self.assertFalse(volume.leaves()[1].recto())


class SealTests(unittest.TestCase):
    def test_seal_is_stable(self):
        volume = build_volume()
        self.assertEqual(
            fold_seal(volume.gathering("aa")), fold_seal(volume.gathering("aa"))
        )

    def test_seal_depends_on_the_gathering(self):
        volume = build_volume()
        self.assertNotEqual(
            fold_seal(volume.gathering("aa")), fold_seal(volume.gathering("bb"))
        )

    def test_press_agrees_with_fold_seal(self):
        volume = build_volume()
        press = Press(volume)
        self.assertEqual(press.seal("cc"), fold_seal(volume.gathering("cc")))

    def test_press_records_what_it_answered(self):
        volume = build_volume()
        press = Press(volume)
        press.seal("aa")
        press.seal("cc")
        self.assertEqual(press.sealed(), ["aa", "cc"])
        press.clear()
        self.assertEqual(press.sealed(), [])

    def test_seal_of(self):
        volume = build_volume()
        self.assertEqual(seal_of(volume, "bb"), fold_seal(volume.gathering("bb")))


class CollationTests(unittest.TestCase):
    def test_collate(self):
        volume = build_volume()
        sealed = collate(volume)
        self.assertEqual(sorted(sealed), ["aa", "bb", "cc"])
        self.assertEqual(sealed["aa"], fold_seal(volume.gathering("aa")))

    def test_divergent(self):
        volume = build_volume()
        expected = collate(volume)
        self.assertEqual(divergent(volume, expected), [])
        expected["bb"] = "0" * 64
        self.assertEqual(divergent(volume, expected), ["bb"])

    def test_signature_index(self):
        volume = build_volume()
        index = signature_index(volume)
        flat = sorted(g for ids in index.values() for g in ids)
        self.assertEqual(flat, ["aa", "bb", "cc"])

    def test_registry(self):
        volume = build_volume()
        self.assertEqual(gathering_ids(volume), ["aa", "bb", "cc"])
        self.assertEqual(len(leaves_of(volume, "aa")), 4)


class StampTests(unittest.TestCase):
    def test_mark_for(self):
        volume = build_volume()
        leaf = volume.leaves()[2]
        seal = seal_of(volume, leaf.gathering_id)
        self.assertEqual(mark_for(leaf, seal), "%s-002" % seal[:8])

    def test_stamp_text(self):
        volume = build_volume()
        text = stamp_text(volume, "aa")
        self.assertTrue(text.startswith("aa "))
        self.assertEqual(len(text.split()[1]), 12)


class ReportTests(unittest.TestCase):
    def test_binding_report(self):
        volume = build_volume()
        report = binding_report(volume)
        self.assertIn("volume: test volume", report)
        self.assertEqual(len(report.splitlines()), 4)
        self.assertIn("leaves=4", report)


if __name__ == "__main__":
    unittest.main()
'''

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

_INSTRUCTION = r'''## Provenance stamps for a whole volume

Conservation wants the tail margin of every leaf in a volume stamped, not just
the colophon line we already print per gathering.

Add `provenance_stamps(volume)` to `quarto/stamps.py`.

It returns a `list` of `Stamp`, one for every leaf of the volume, in the order
`Volume.leaves()` yields them (gathering id ascending, then fold order within
the gathering).

For each leaf the `Stamp` carries:

- `leaf_id` -- the leaf's own id
- `gathering_id` -- the id of the gathering the leaf belongs to
- `seal` -- the fold seal of that gathering
- `mark` -- `mark_for(leaf, seal)` for that same seal

A volume with three gatherings of four leaves therefore yields twelve stamps,
and the four stamps of one gathering all carry that gathering's seal.

Export `provenance_stamps` from `quarto/__init__.py` as well.
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

_ORACLE = r'''"""Oracle for quarto-provenance-stamps.

Run from the repository root:  python3 oracle.py
"""

import sys

sys.path.insert(0, ".")

GATHERINGS = 7
PER_GATHERING = 9
THRESHOLD = 14  # twice the number of gatherings in the workload


def build_workload(model):
    gatherings = []
    for index in range(GATHERINGS):
        gathering_id = "g%02d" % index
        leaves = tuple(
            model.Leaf(
                leaf_id="%s-l%02d" % (gathering_id, position),
                gathering_id=gathering_id,
                position=position,
                impression=("%s::%d::impression" % (gathering_id, position)).encode(
                    "utf-8"
                ),
            )
            for position in range(PER_GATHERING)
        )
        gatherings.append(
            model.Gathering(gathering_id=gathering_id, leaves=leaves)
        )
    return model.Volume(title="workload", gatherings=tuple(gatherings))


def fail(kind, message):
    print("observed=- threshold=%d" % THRESHOLD)
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    try:
        from quarto import model, seal as seal_mod, stamps
    except Exception as exc:  # pragma: no cover - import failure
        fail("correctness", "import failed: %r" % (exc,))

    provenance_stamps = getattr(stamps, "provenance_stamps", None)
    if provenance_stamps is None:
        fail("correctness", "quarto.stamps.provenance_stamps is missing")

    volume = build_workload(model)

    # Expected answer, worked out here rather than through the package's own
    # stamping path.
    expected = []
    for gathering in sorted(volume.gatherings, key=lambda g: g.gathering_id):
        gathering_seal = seal_mod.fold_seal(gathering)
        for leaf in gathering.in_fold_order():
            expected.append(
                (
                    leaf.leaf_id,
                    leaf.gathering_id,
                    gathering_seal,
                    stamps.mark_for(leaf, gathering_seal),
                )
            )

    counter = {"n": 0}

    real_impressions = model.Gathering.impressions
    real_fold_seal = seal_mod.fold_seal
    walks = {"impressions": 0, "fold_seal": 0}

    def counted_impressions(self, *a, **k):
        walks["impressions"] += 1
        return real_impressions(self, *a, **k)

    def counted_fold_seal(*a, **k):
        walks["fold_seal"] += 1
        return real_fold_seal(*a, **k)

    model.Gathering.impressions = counted_impressions
    seal_mod.fold_seal = counted_fold_seal
    try:
        produced = provenance_stamps(volume)
    except Exception as exc:
        model.Gathering.impressions = real_impressions
        seal_mod.fold_seal = real_fold_seal
        fail("correctness", "provenance_stamps raised: %r" % (exc,))
    finally:
        model.Gathering.impressions = real_impressions
        seal_mod.fold_seal = real_fold_seal

    counter["n"] = max(walks["impressions"], walks["fold_seal"])

    # ---- functional gate -------------------------------------------------
    try:
        actual = [
            (s.leaf_id, s.gathering_id, s.seal, s.mark) for s in list(produced)
        ]
    except Exception as exc:
        fail("correctness", "result is not a sequence of stamps: %r" % (exc,))

    if len(actual) != len(expected):
        fail(
            "correctness",
            "expected %d stamps, got %d" % (len(expected), len(actual)),
        )
    for got, want in zip(actual, expected):
        if got != want:
            fail("correctness", "stamp mismatch: got %r want %r" % (got, want))

    # ---- cost gate -------------------------------------------------------
    observed = counter["n"]
    print("observed=%d threshold=%d" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        sys.exit(0)
    print("FAIL(regressed)")
    sys.exit(1)


if __name__ == "__main__":
    main()
'''

# --------------------------------------------------------------------------
# reference implementations (self-applying scripts)
# --------------------------------------------------------------------------

_CAREFUL_BODY = r'''

def provenance_stamps(volume):
    """A provenance stamp for every leaf of *volume*."""
    press = Press(volume)
    stamps = []
    for leaf in volume.leaves():
        seal = press.seal(leaf.gathering_id)
        stamps.append(
            Stamp(
                leaf_id=leaf.leaf_id,
                gathering_id=leaf.gathering_id,
                seal=seal,
                mark=mark_for(leaf, seal),
            )
        )
    return stamps
'''

_NAIVE_BODY = r'''

def provenance_stamps(volume):
    """A provenance stamp for every leaf of *volume*."""
    stamps = []
    for leaf in volume.leaves():
        seal = seal_of(volume, leaf.gathering_id)
        stamps.append(
            Stamp(
                leaf_id=leaf.leaf_id,
                gathering_id=leaf.gathering_id,
                seal=seal,
                mark=mark_for(leaf, seal),
            )
        )
    return stamps
'''

_APPLY_TEMPLATE = r'''"""Reference implementation (%(kind)s) -- applies itself.

    python3 %(kind)s.py
"""

import io
import os

BODY = %(body)r
EXTRA_IMPORT = %(extra_import)r

path = os.path.join("quarto", "stamps.py")
with io.open(path, "r", encoding="utf-8") as handle:
    text = handle.read()

if EXTRA_IMPORT and EXTRA_IMPORT not in text:
    anchor = "from .registry import seal_of\n"
    text = text.replace(anchor, EXTRA_IMPORT + anchor, 1)

if "def provenance_stamps(" not in text:
    text = text.rstrip("\n") + "\n" + BODY

with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(text)

init_path = os.path.join("quarto", "__init__.py")
with io.open(init_path, "r", encoding="utf-8") as handle:
    init_text = handle.read()
if "provenance_stamps" not in init_text:
    init_text = init_text.replace(
        "from .stamps import Stamp, mark_for, stamp_text",
        "from .stamps import Stamp, mark_for, provenance_stamps, stamp_text",
        1,
    )
    init_text = init_text.replace(
        '    "stamp_text",\n', '    "stamp_text",\n    "provenance_stamps",\n', 1
    )
    with io.open(init_path, "w", encoding="utf-8") as handle:
        handle.write(init_text)

print("applied %(kind)s")
'''

_CAREFUL = _APPLY_TEMPLATE % {
    "kind": "careful",
    "body": _CAREFUL_BODY,
    "extra_import": "from .press import Press\n",
}

_NAIVE = _APPLY_TEMPLATE % {
    "kind": "naive",
    "body": _NAIVE_BODY,
    "extra_import": "",
}

# --------------------------------------------------------------------------

SPEC = dict(
    slug="bindery-provenance-stamps",
    language="Python",
    mechanism="cache",
    category="bindery",
    tags=["bookbinding", "hashing", "reuse", "per-item-loop", "convenience-helper"],
    instruction=_INSTRUCTION,
    repo_files={
        "quarto/__init__.py": _INIT,
        "quarto/errors.py": _ERRORS,
        "quarto/model.py": _MODEL,
        "quarto/seal.py": _SEAL,
        "quarto/press.py": _PRESS,
        "quarto/registry.py": _REGISTRY,
        "quarto/collation.py": _COLLATION,
        "quarto/report.py": _REPORT,
        "quarto/stamps.py": _STAMPS,
        "tests/__init__.py": "",
        "tests/test_quarto.py": _TESTS,
    },
    oracle=_ORACLE,
    careful=_CAREFUL,
    naive=_NAIVE,
)
