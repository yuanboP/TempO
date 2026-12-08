"""Benchmark task: loomcraft cross-reference (batched canonicalisation)."""

INIT_PY = '''"""loomcraft -- tools for comparing weaving drafts."""

from .drafts import Draft
from .normalize import canonical_form, canonical_forms
from .registry import Registry

__all__ = ["Draft", "canonical_form", "canonical_forms", "Registry"]
'''

DRAFTS_PY = '''"""The draft record itself."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Draft:
    """A weaving draft: which shaft each warp end is threaded on."""

    name: str
    shafts: int
    threading: tuple
    treadling: tuple = ()

    def __post_init__(self):
        if self.shafts < 1:
            raise ValueError("a draft needs at least one shaft")
        for end in self.threading:
            if not 0 <= end < self.shafts:
                raise ValueError("threading refers to a shaft the loom lacks")

    def relabelled(self, shift):
        """The same cloth with every shaft number moved along by ``shift``."""
        moved = tuple((end + shift) % self.shafts for end in self.threading)
        return Draft(self.name + "'", self.shafts, moved, self.treadling)

    def ends(self):
        return len(self.threading)
'''

SYMMETRY_PY = '''"""Shaft relabelings that leave a threading describing the same cloth.

A loom does not care which physical shaft carries which warp end, so two
threadings that differ only by sliding every shaft number along the loom -- or
by reading the loom from the far side -- weave identical cloth.  The atlas
below enumerates those relabelings for every loom width up to the one asked
for, so a threading can be rewritten into whichever of its equivalents sorts
first.
"""


def _relabeling(width, shift, step):
    return tuple((step * i + shift) % width for i in range(width))


def build_symmetry_atlas(width):
    """Relabelings available on a loom of ``width`` shafts, and narrower."""
    if width < 1:
        raise ValueError("a loom has at least one shaft")
    atlas = {}
    for w in range(1, width + 1):
        maps = set()
        for step in (1, -1):
            for shift in range(w):
                maps.add(_relabeling(w, shift, step))
        atlas[w] = tuple(sorted(maps))
    return atlas
'''

NORMALIZE_PY = '''"""Reducing drafts to the form used for comparison."""

from . import symmetry


def _reduce(draft, atlas):
    relabelings = atlas[draft.shafts]
    best = min(tuple(m[end] for end in draft.threading) for m in relabelings)
    return (draft.shafts, best, tuple(draft.treadling))


def canonical_forms(drafts):
    """Canonical form of every draft in ``drafts``, in the order given."""
    drafts = list(drafts)
    if not drafts:
        return []
    atlas = symmetry.build_symmetry_atlas(max(d.shafts for d in drafts))
    return [_reduce(d, atlas) for d in drafts]


def canonical_form(draft):
    """Canonical form of a single draft."""
    return canonical_forms([draft])[0]
'''

REGISTRY_PY = '''"""A collection of drafts that can be looked up by canonical form."""

from .normalize import canonical_forms


class Registry:
    """Holds drafts and answers questions about the forms they carry."""

    def __init__(self, drafts=()):
        self._drafts = list(drafts)
        self._index = None

    def __len__(self):
        return len(self._drafts)

    def drafts(self):
        return tuple(self._drafts)

    def add(self, draft):
        self._drafts.append(draft)
        self._index = None

    def extend(self, drafts):
        self._drafts.extend(drafts)
        self._index = None

    def _by_form(self):
        if self._index is None:
            index = {}
            for draft, form in zip(self._drafts, canonical_forms(self._drafts)):
                index.setdefault(form, []).append(draft)
            self._index = index
        return self._index

    def forms(self):
        """Every canonical form held, as a set."""
        return set(self._by_form())

    def lookup(self, form):
        """Drafts carrying ``form``, in the order they were added."""
        return tuple(self._by_form().get(form, ()))

    def families(self):
        """Groups of two or more drafts that weave the same cloth."""
        return [tuple(group) for group in self._by_form().values() if len(group) > 1]
'''

CONCORDANCE_PY = '''"""Comparing a studio's drafts against a shared archive."""

from .normalize import canonical_form, canonical_forms


def shared_forms(local, archive):
    """Canonical forms held by both collections, first seen in local order."""
    held = set(canonical_forms(archive))
    seen = set()
    out = []
    for form in canonical_forms(local):
        if form in held and form not in seen:
            seen.add(form)
            out.append(form)
    return out


def unmatched(local, archive):
    """Local drafts whose canonical form the archive does not hold."""
    local = list(local)
    held = set(canonical_forms(archive))
    return [d for d, form in zip(local, canonical_forms(local)) if form not in held]


def is_registered(draft, registry):
    """Whether one draft already appears in ``registry``."""
    return canonical_form(draft) in registry.forms()
'''

REPORT_PY = '''"""Human-readable summaries of a collection."""

from .normalize import canonical_forms


def form_counts(drafts):
    """How many drafts carry each canonical form."""
    counts = {}
    for form in canonical_forms(drafts):
        counts[form] = counts.get(form, 0) + 1
    return counts


def summary_lines(drafts):
    """One line per draft, tagging the ones that share a form with another."""
    drafts = list(drafts)
    counts = form_counts(drafts)
    lines = []
    for draft, form in zip(drafts, canonical_forms(drafts)):
        tag = "shared" if counts[form] > 1 else "unique"
        lines.append("%s (%d shafts, %d ends) %s" % (draft.name, draft.shafts, draft.ends(), tag))
    return lines
'''

TEST_NORMALIZE = '''import unittest

from loomcraft.drafts import Draft
from loomcraft.normalize import canonical_form, canonical_forms


class CanonicalTests(unittest.TestCase):
    def test_relabelled_draft_has_same_form(self):
        base = Draft("twill", 4, (0, 1, 2, 3, 0, 1), (0, 1))
        self.assertEqual(canonical_form(base), canonical_form(base.relabelled(2)))

    def test_reversed_reading_has_same_form(self):
        base = Draft("plain", 4, (0, 1, 2, 3), ())
        mirrored = Draft("plain-m", 4, (0, 3, 2, 1), ())
        self.assertEqual(canonical_form(base), canonical_form(mirrored))

    def test_different_treadling_is_a_different_form(self):
        a = Draft("a", 4, (0, 1, 2, 3), (0, 1))
        b = Draft("b", 4, (0, 1, 2, 3), (1, 0))
        self.assertNotEqual(canonical_form(a), canonical_form(b))

    def test_batch_matches_one_at_a_time(self):
        drafts = [
            Draft("a", 4, (0, 1, 2, 3), (0,)),
            Draft("b", 6, (0, 2, 4, 1), (1,)),
            Draft("c", 3, (0, 1, 1, 2), ()),
        ]
        self.assertEqual(canonical_forms(drafts), [canonical_form(d) for d in drafts])

    def test_empty_batch(self):
        self.assertEqual(canonical_forms([]), [])

    def test_threading_is_validated(self):
        with self.assertRaises(ValueError):
            Draft("bad", 2, (0, 1, 2))


if __name__ == "__main__":
    unittest.main()
'''

TEST_REGISTRY = '''import unittest

from loomcraft.drafts import Draft
from loomcraft.normalize import canonical_form
from loomcraft.registry import Registry


def sample():
    return [
        Draft("goose-eye", 4, (0, 1, 2, 3, 2, 1), (0, 1)),
        Draft("goose-eye-copy", 4, (1, 2, 3, 0, 3, 2), (0, 1)),
        Draft("rosepath", 4, (0, 1, 2, 1), (0,)),
    ]


class RegistryTests(unittest.TestCase):
    def test_lookup_returns_every_carrier_in_order(self):
        drafts = sample()
        reg = Registry(drafts)
        found = reg.lookup(canonical_form(drafts[0]))
        self.assertEqual([d.name for d in found], ["goose-eye", "goose-eye-copy"])

    def test_lookup_of_absent_form(self):
        reg = Registry(sample())
        stranger = Draft("stranger", 5, (0, 1, 2, 3, 4), ())
        self.assertEqual(reg.lookup(canonical_form(stranger)), ())

    def test_families(self):
        reg = Registry(sample())
        families = reg.families()
        self.assertEqual(len(families), 1)
        self.assertEqual({d.name for d in families[0]}, {"goose-eye", "goose-eye-copy"})

    def test_adding_refreshes_the_answer(self):
        drafts = sample()
        reg = Registry(drafts[:1])
        self.assertEqual(reg.families(), [])
        reg.add(drafts[1])
        self.assertEqual(len(reg.families()), 1)
        self.assertEqual(len(reg), 2)


if __name__ == "__main__":
    unittest.main()
'''

TEST_CONCORDANCE = '''import unittest

from loomcraft.concordance import is_registered, shared_forms, unmatched
from loomcraft.drafts import Draft
from loomcraft.normalize import canonical_form
from loomcraft.registry import Registry


LOCAL = [
    Draft("mine-1", 4, (0, 1, 2, 3, 2, 1), (0, 1)),
    Draft("mine-2", 4, (0, 1, 2, 1), (0,)),
    Draft("mine-3", 6, (0, 2, 4, 5), (1,)),
]

ARCHIVE = [
    Draft("arch-1", 4, (2, 3, 0, 1, 0, 3), (0, 1)),
    Draft("arch-2", 5, (0, 1, 2, 3, 4), ()),
]


class ConcordanceTests(unittest.TestCase):
    def test_shared_forms(self):
        self.assertEqual(shared_forms(LOCAL, ARCHIVE), [canonical_form(LOCAL[0])])

    def test_shared_forms_are_not_repeated(self):
        doubled = LOCAL + [LOCAL[0]]
        self.assertEqual(len(shared_forms(doubled, ARCHIVE)), 1)

    def test_unmatched(self):
        self.assertEqual([d.name for d in unmatched(LOCAL, ARCHIVE)], ["mine-2", "mine-3"])

    def test_unmatched_against_nothing(self):
        self.assertEqual(len(unmatched(LOCAL, [])), 3)

    def test_is_registered(self):
        reg = Registry(ARCHIVE)
        self.assertTrue(is_registered(LOCAL[0], reg))
        self.assertFalse(is_registered(LOCAL[1], reg))


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORT = '''import unittest

from loomcraft.drafts import Draft
from loomcraft.report import form_counts, summary_lines


DRAFTS = [
    Draft("a", 4, (0, 1, 2, 3), (0,)),
    Draft("b", 4, (1, 2, 3, 0), (0,)),
    Draft("c", 4, (0, 0, 1, 1), (0,)),
]


class ReportTests(unittest.TestCase):
    def test_form_counts(self):
        counts = form_counts(DRAFTS)
        self.assertEqual(sorted(counts.values()), [1, 2])

    def test_summary_lines(self):
        lines = summary_lines(DRAFTS)
        self.assertEqual(len(lines), 3)
        self.assertIn("shared", lines[0])
        self.assertIn("unique", lines[2])

    def test_empty(self):
        self.assertEqual(summary_lines([]), [])


if __name__ == "__main__":
    unittest.main()
'''

README = '''# loomcraft

Small tools for a weaving studio: record drafts, reduce them to the form used
for comparison, and check a studio's shelf against a shared archive.

    python3 -m unittest discover -s tests -t .
'''

INSTRUCTION = """## Line a studio's drafts up with the archive

`loomcraft.concordance` can already say which canonical forms two collections
have in common, and which local drafts the archive has never seen. What it
cannot say is *which* archive drafts a particular local draft lines up with,
which is what a weaver actually wants when returning a borrowed folder.

Add `crosswalk(local, archive)` to `loomcraft/concordance.py`.

`local` and `archive` are each an iterable of `Draft`. A local draft
corresponds to an archive draft when the two have the same canonical form.

Return a list of `(draft, matches)` pairs:

- one pair per local draft that has at least one correspondence in `archive`;
- local drafts with no correspondence are left out entirely;
- pairs appear in the order the local drafts were given;
- `matches` is a tuple of the corresponding archive drafts, in the order they
  appear in `archive`;
- if the same draft appears twice in `local`, it produces two pairs;
- if two archive drafts correspond to one local draft, both appear in that
  local draft's `matches`;
- either collection being empty gives `[]`.

Example: with `local = [rosepath, birdseye]` and
`archive = [birdseye_relabelled, monks_belt, birdseye]`, the result is
`[(birdseye, (birdseye_relabelled, birdseye))]` -- rosepath is dropped because
the archive holds nothing that weaves the same cloth.
"""

ORACLE = """# Oracle for loomcraft crosswalk. Run with python3 from the repo root.
import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 10


def fail(kind, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % kind)
    sys.exit(0)


try:
    from loomcraft.drafts import Draft
    from loomcraft.normalize import canonical_forms
    from loomcraft import symmetry
    from loomcraft import concordance
except Exception:
    fail("correctness", traceback.format_exc())

crosswalk = getattr(concordance, "crosswalk", None)
if crosswalk is None:
    fail("correctness", "loomcraft.concordance.crosswalk is missing")


def expected(local, archive):
    local = list(local)
    archive = list(archive)
    if not local or not archive:
        return []
    held = {}
    for draft, form in zip(archive, canonical_forms(archive)):
        held.setdefault(form, []).append(draft)
    out = []
    for draft, form in zip(local, canonical_forms(local)):
        hits = held.get(form)
        if hits:
            out.append((draft, tuple(hits)))
    return out


def shape(result):
    # normalise whatever the implementation returned into comparable names
    out = []
    for item in list(result):
        head = item[0]
        tail = item[1]
        out.append((head.name, tuple(m.name for m in tail)))
    return out


def make(name, shafts, seed, ends=10):
    threading = tuple((seed * i + i * i + seed) % shafts for i in range(ends))
    treadling = tuple((seed + i) % 4 for i in range(4))
    return Draft(name, shafts, threading, treadling)


rosepath = Draft("rosepath", 4, (0, 1, 2, 1, 0, 3), (0, 1))
birdseye = Draft("birdseye", 4, (0, 1, 2, 3, 2, 1), (0, 1))
birdseye_moved = birdseye.relabelled(1)
birdseye_again = Draft("birdseye-again", 4, (0, 1, 2, 3, 2, 1), (0, 1))
monks = Draft("monks-belt", 5, (0, 1, 2, 3, 4), ())

FIXTURES = [
    ([], []),
    ([rosepath, birdseye], []),
    ([], [birdseye]),
    ([rosepath, birdseye], [birdseye_moved, monks, birdseye_again]),
    ([birdseye, birdseye], [birdseye_moved]),
    ([rosepath], [monks]),
    ([make("l%d" % i, 4 + i % 3, i) for i in range(9)],
     [make("a%d" % i, 4 + i % 3, i // 2) for i in range(9)]),
]

for local, archive in FIXTURES:
    try:
        got = shape(crosswalk(local, archive))
    except Exception:
        fail("correctness", traceback.format_exc())
    want = shape(expected(local, archive))
    if got != want:
        fail("correctness", "on %d/%d drafts expected %r got %r" % (len(local), len(archive), want, got))

LOCAL = [make("L%d" % i, 4 + i % 3, i) for i in range(30)]
ARCHIVE = [make("A%d" % i, 4 + i % 3, i) for i in range(30)]

calls = {"n": 0}
original = symmetry.build_symmetry_atlas


def counted(width):
    calls["n"] += 1
    return original(width)


symmetry.build_symmetry_atlas = counted
try:
    result = crosswalk(LOCAL, ARCHIVE)
finally:
    symmetry.build_symmetry_atlas = original

if shape(result) != shape(expected(LOCAL, ARCHIVE)):
    fail("correctness", "workload result differs from the specified behaviour")

print("observed=%d threshold=%d" % (calls["n"], THRESHOLD))
if calls["n"] <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
"""

CAREFUL = """# Self-applying reference: the careful implementation.
import os

PATH = os.path.join("loomcraft", "concordance.py")

ADDITION = '''
def crosswalk(local, archive):
    "Pair each local draft with the archive drafts that weave the same cloth."
    local = list(local)
    archive = list(archive)
    if not local or not archive:
        return []
    held = {}
    for draft, form in zip(archive, canonical_forms(archive)):
        bucket = held.get(form)
        if bucket is None:
            bucket = []
            held[form] = bucket
        bucket.append(draft)
    pairs = []
    for draft, form in zip(local, canonical_forms(local)):
        matches = held.get(form)
        if not matches:
            continue
        pairs.append((draft, tuple(matches)))
    return pairs
'''

src = open(PATH).read().rstrip()
open(PATH, "w").write(src + "\\n\\n" + ADDITION.lstrip() + "\\n")
"""

NAIVE = """# Self-applying reference: the correct but costly implementation.
import os

PATH = os.path.join("loomcraft", "concordance.py")

ADDITION = '''
def crosswalk(local, archive):
    "Pair each local draft with the archive drafts that weave the same cloth."
    archive = list(archive)
    pairs = []
    for draft in local:
        matches = tuple(
            other for other in archive
            if canonical_form(other) == canonical_form(draft)
        )
        if matches:
            pairs.append((draft, matches))
    return pairs
'''

src = open(PATH).read().rstrip()
open(PATH, "w").write(src + "\\n\\n" + ADDITION.lstrip() + "\\n")
"""

SPEC = dict(
    slug="loomcraft-draft-crosswalk",
    language="Python",
    mechanism="batch",
    category="weaving",
    tags=["batch", "canonicalisation", "collection-comparison", "quadratic-regression"],
    instruction=INSTRUCTION,
    repo_files={
        "loomcraft/__init__.py": INIT_PY,
        "loomcraft/drafts.py": DRAFTS_PY,
        "loomcraft/symmetry.py": SYMMETRY_PY,
        "loomcraft/normalize.py": NORMALIZE_PY,
        "loomcraft/registry.py": REGISTRY_PY,
        "loomcraft/concordance.py": CONCORDANCE_PY,
        "loomcraft/report.py": REPORT_PY,
        "tests/__init__.py": "",
        "tests/test_normalize.py": TEST_NORMALIZE,
        "tests/test_registry.py": TEST_REGISTRY,
        "tests/test_concordance.py": TEST_CONCORDANCE,
        "tests/test_report.py": TEST_REPORT,
        "README.md": README,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
