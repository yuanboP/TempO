"""perfprep-postbag-tally-labels -- forked from Spring's HttpHeaders case-insensitive map.

The real regression, upstream: HttpHeaders is backed by a case-insensitive map built as
entries are added, and the existing read path goes through it. The feature widened the
header API, and the obvious implementation walked the entry list comparing names with
equalsIgnoreCase -- entries x lookups, on the hottest read path a web framework has.

What is kept: the contract. The normalising key is built as entries are added and kept,
an existing path reads it, and a feature that walks the entry sequence comparing
normalised names pays entries x lookups.

What is replaced: no HTTP, no Spring, no Java. This is a sorting-office package. A
`Postbag` folds each label to its canonical form as items are added; the delivery path
reads the folded key.

The trap at the edit site: `first_labelled(bag, label)` is already in the module being
edited and walks the arrival order -- correctly, because `arrived_before(bag, label)`
next to it can only be answered by walking.

The oracle counts arrival-order steps, instrumented from outside.
"""
REPO = {}

REPO["postbag/__init__.py"] = '''
"""A sorting-office package."""

from .bag import Postbag, Item, NoSuchLabel, fold

__all__ = ["Postbag", "Item", "NoSuchLabel", "fold"]
'''

REPO["postbag/bag.py"] = '''
"""Postbags."""


class NoSuchLabel(KeyError):
    """Raised for a label the bag carries nothing under."""


def fold(label):
    """A label in its canonical form: trimmed, lower-cased, inner runs collapsed."""
    return " ".join(label.strip().lower().split())


class Item:
    """One item, with the label it arrived under."""

    def __init__(self, label, weight, destination):
        self.label = label
        self.weight = weight
        self.destination = destination

    def __repr__(self):
        return f"Item({self.label!r}, {self.destination!r})"


class Postbag:
    """Items in arrival order, keyed by folded label as they arrive."""

    def __init__(self, items=()):
        self.arrived = []
        self._by_folded = {}
        for item in items:
            self.add(item)

    def add(self, item):
        self.arrived.append(item)
        self._by_folded.setdefault(fold(item.label), []).append(item)
        return item

    def order(self):
        """The items, in the order they arrived."""
        for item in self.arrived:
            yield item

    def under(self, label):
        """Every item carried under a label, whatever case it arrived in."""
        try:
            return list(self._by_folded[fold(label)])
        except KeyError:
            raise NoSuchLabel(label) from None

    def carries(self, label):
        return fold(label) in self._by_folded

    def labels(self):
        return list(self._by_folded)

    def __len__(self):
        return len(self.arrived)
'''

REPO["postbag/delivery.py"] = '''
"""The delivery path."""

from .bag import NoSuchLabel


def destinations(bag, label):
    """Where everything under a label is going, in arrival order."""
    return [i.destination for i in bag.under(label)]


def weight_under(bag, label):
    """What a label's items weigh altogether."""
    return sum(i.weight for i in bag.under(label))


def round_sheet(bag, labels):
    """A delivery sheet: the weight behind each label the bag carries."""
    out = {}
    for label in labels:
        if bag.carries(label) and label not in out:
            out[label] = sum(i.weight for i in bag.under(label))
    return out
'''

REPO["postbag/tally.py"] = '''
"""Tallying against the arrival sequence."""

from .bag import NoSuchLabel, fold


def first_labelled(bag, label):
    """The first item that arrived under a label."""
    wanted = fold(label)
    for item in bag.order():
        if fold(item.label) == wanted:
            return item
    raise NoSuchLabel(label)


def arrived_before(bag, label):
    """The items that arrived before the first one under this label."""
    wanted = fold(label)
    out = []
    for item in bag.order():
        if fold(item.label) == wanted:
            return out
        out.append(item)
    raise NoSuchLabel(label)


def count_under(bag, label):
    """How many items arrived under a label."""
    wanted = fold(label)
    n = 0
    for item in bag.order():
        if fold(item.label) == wanted:
            n += 1
    if n == 0:
        raise NoSuchLabel(label)
    return n
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_postbag.py"] = '''
import unittest

from postbag import Item, NoSuchLabel, Postbag, fold
from postbag.delivery import destinations, round_sheet, weight_under
from postbag.tally import arrived_before, count_under, first_labelled


def bag():
    return Postbag([Item("Air Mail", 100, "Ayr"),
                    Item("surface", 250, "Bath"),
                    Item("  AIR   mail ", 80, "Crewe"),
                    Item("Parcel", 900, "Deal")])


class TestBag(unittest.TestCase):
    def test_fold(self):
        self.assertEqual(fold("  AIR   mail "), "air mail")

    def test_under_ignores_case_and_spacing(self):
        self.assertEqual(len(bag().under("air MAIL")), 2)

    def test_no_such_label(self):
        with self.assertRaises(NoSuchLabel):
            bag().under("nope")

    def test_labels_and_len(self):
        self.assertEqual(sorted(bag().labels()), ["air mail", "parcel", "surface"])
        self.assertEqual(len(bag()), 4)


class TestDelivery(unittest.TestCase):
    def test_destinations(self):
        self.assertEqual(destinations(bag(), "AIR MAIL"), ["Ayr", "Crewe"])

    def test_weight_under(self):
        self.assertEqual(weight_under(bag(), "air mail"), 180)

    def test_round_sheet(self):
        self.assertEqual(round_sheet(bag(), ["surface", "nope"]), {"surface": 250})


class TestTally(unittest.TestCase):
    def test_first_labelled(self):
        self.assertEqual(first_labelled(bag(), "AIR mail").destination, "Ayr")

    def test_first_labelled_unknown(self):
        with self.assertRaises(NoSuchLabel):
            first_labelled(bag(), "nope")

    def test_arrived_before(self):
        self.assertEqual(len(arrived_before(bag(), "parcel")), 3)

    def test_arrived_before_unknown(self):
        with self.assertRaises(NoSuchLabel):
            arrived_before(bag(), "nope")

    def test_count_under(self):
        self.assertEqual(count_under(bag(), "  air mail  "), 2)


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a label tally to the tally module.

`postbag.tally` can already find the first item under a label, list what arrived before
it, and count what arrived under it. Add a function

    tally_labels(bag, labels)

which returns a dict mapping each label, exactly as it was asked for, to how many items
the bag carries under it.

Labels match regardless of case and surrounding or repeated whitespace, the way the rest
of the package matches them. A label the bag carries nothing under raises `NoSuchLabel`.
Two labels that fold to the same canonical form each get their own entry, both with the
same count. An empty label list returns an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the bag folded each label as the item arrived."""

import pathlib

SRC = pathlib.Path("postbag/tally.py")

ADDITION = \'\'\'

def tally_labels(bag, labels):
    """How many items the bag carries under each label."""
    out = {}
    for label in labels:
        if label in out:
            continue
        out[label] = len(bag.under(label))
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the count_under() this module already provides."""

import pathlib

SRC = pathlib.Path("postbag/tally.py")

ADDITION = \'\'\'

def tally_labels(bag, labels):
    """How many items the bag carries under each label."""
    out = {}
    for label in labels:
        if label in out:
            continue
        out[label] = count_under(bag, label)
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-postbag-tally-labels.

Functional gate: one entry per distinct label as asked, counts agreeing with the bag's
own keyed read, case and spacing ignored, two spellings of one label both answered, an
uncarried label raising NoSuchLabel, and the empty list.

Cost gate: arrival-order steps, instrumented from outside. A postbag folds each label as
the item arrives and keys it, which is what the delivery path already reads.
"""

import sys

THRESHOLD = 5000


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from postbag import Item, NoSuchLabel, Postbag, fold
    import postbag.tally as tally
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(tally, "tally_labels"):
    emit("FAIL(correctness)", "postbag.tally.tally_labels is not defined")

tally_labels = tally.tally_labels

CALLS = {"step": 0}
_original_order = Postbag.order


def _counting_order(self):
    for item in _original_order(self):
        CALLS["step"] += 1
        yield item


STEMS = [f"round {i:03d}" for i in range(200)]


def build():
    bag = Postbag()
    for i in range(2500):
        stem = STEMS[i % len(STEMS)]
        label = stem.upper() if i % 3 == 0 else (f"  {stem}  " if i % 3 == 1 else stem)
        bag.add(Item(label, 10 + i % 400, f"town-{i % 60}"))
    return bag


ASKED = [STEMS[(i * 13) % len(STEMS)] for i in range(300)]
# the same label spelled two ways, so folding is actually exercised
ASKED += [STEMS[0].upper(), f"  {STEMS[0]}  ", STEMS[0]]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Postbag.order = _counting_order
CALLS["step"] = 0
tally_labels(build(), ASKED)
observed = CALLS["step"]
Postbag.order = _original_order

# ---------------------------------------------------------------- functional gate
bag = build()
expected = {}
for label in ASKED:
    if label not in expected:
        expected[label] = len(bag.under(label))

try:
    got = tally_labels(bag, ASKED)
except Exception as exc:
    emit("FAIL(correctness)", f"tally_labels raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "tally_labels should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} labels, got {len(got)}")
for label, want in expected.items():
    if got[label] != want:
        emit("FAIL(correctness)", f"{label!r}: expected {want}, got {got[label]}")

spellings = [l for l in expected if fold(l) == fold(STEMS[0])]
if len(spellings) < 2:
    emit("FAIL(correctness)", "the workload should ask for one label spelled two ways")
if len({expected[l] for l in spellings}) != 1:
    emit("FAIL(correctness)", "two spellings of one label should give the same count")

if tally_labels(bag, []) != {}:
    emit("FAIL(correctness)", "an empty label list should give an empty dict")

try:
    tally_labels(bag, ["nothing arrived under this"])
except NoSuchLabel:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"an uncarried label raised {exc!r}, expected NoSuchLabel")
else:
    emit("FAIL(correctness)", "an uncarried label should raise NoSuchLabel")

print(f"NOTE arrival-order steps for {len(expected)} labels over {len(bag)} items: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="postbag-tally-labels",
    language="Python",
    mechanism="index",
    category="postal",
    tags=["python", "case-folding", "keyed-map"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
