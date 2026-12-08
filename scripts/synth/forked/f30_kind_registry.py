"""perfprep-signalbox-select-berths -- forked from kube-state-metrics' resource filtering.

The real regression, upstream: the metrics registry keeps its collectors keyed by
resource kind, built when the store is wired up, and the existing scrape path reads that
map. The feature added request-time filtering by resource name, and the obvious
implementation walked the registered collector list per requested name -- collectors x
names on a path that runs per scrape.

What is kept: the contract. The registry is keyed when it is wired, an existing path
reads the key, and a feature that walks the registration sequence pays registrations x
requests.

What is replaced: no Kubernetes, no metrics, no Go. This is a railway signalling package.
A `Signalbox` keys its berths by track code when it is commissioned; the panel reads the
key.

The trap at the edit site: `first_on(box, code)` is already in the module being edited
and walks the commissioning order -- correctly, because `commissioned_before(box, code)`
next to it can only be answered by walking.

The oracle counts commissioning-order steps, instrumented from outside.
"""
REPO = {}

REPO["signalbox/__init__.py"] = '''
"""A railway signalling package."""

from .box import Signalbox, Berth, UnknownTrack

__all__ = ["Signalbox", "Berth", "UnknownTrack"]
'''

REPO["signalbox/box.py"] = '''
"""Signalboxes and the berths they hold."""


class UnknownTrack(KeyError):
    """Raised for a track code the box does not hold."""


class Berth:
    """One berth on the panel."""

    def __init__(self, code, description, aspect="red", length=0):
        self.code = code
        self.description = description
        self.aspect = aspect
        self.length = length

    def __repr__(self):
        return f"Berth({self.code!r}, {self.aspect!r})"


class Signalbox:
    """Berths in commissioning order, keyed by track code when commissioned."""

    def __init__(self, berths):
        self.commissioned = list(berths)
        self._by_code = {}
        for berth in self.commissioned:
            self._by_code.setdefault(berth.code, berth)

    def order(self):
        """The berths, in the order they were commissioned."""
        for berth in self.commissioned:
            yield berth

    def on(self, code):
        """The berth held under a track code."""
        try:
            return self._by_code[code]
        except KeyError:
            raise UnknownTrack(code) from None

    def holds(self, code):
        return code in self._by_code

    def codes(self):
        return [b.code for b in self.commissioned]

    def __len__(self):
        return len(self.commissioned)
'''

REPO["signalbox/panel.py"] = '''
"""The signaller's panel."""

from .box import UnknownTrack


def aspect(box, code):
    """What one berth is showing."""
    return box.on(code).aspect


def aspects(box, codes):
    """What each of these berths is showing, skipping ones the box does not hold."""
    out = {}
    for code in codes:
        if box.holds(code) and code not in out:
            out[code] = box.on(code).aspect
    return out


def clear(box, codes):
    """Which of these berths are showing a proceed aspect, in the order given."""
    return [c for c in codes if box.holds(c) and box.on(c).aspect != "red"]
'''

REPO["signalbox/selection.py"] = '''
"""Selecting berths out of the commissioning sequence."""

from .box import UnknownTrack


def first_on(box, code):
    """The first berth commissioned under a track code."""
    for berth in box.order():
        if berth.code == code:
            return berth
    raise UnknownTrack(code)


def commissioned_before(box, code):
    """The berths commissioned before this one, in commissioning order."""
    out = []
    for berth in box.order():
        if berth.code == code:
            return out
        out.append(berth)
    raise UnknownTrack(code)


def description_of(box, code):
    """What the panel calls a berth."""
    return first_on(box, code).description
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_signalbox.py"] = '''
import unittest

from signalbox import Berth, Signalbox, UnknownTrack
from signalbox.panel import aspect, aspects, clear
from signalbox.selection import commissioned_before, description_of, first_on


def box():
    return Signalbox([Berth("T101", "Up Main", "green", 400),
                      Berth("T102", "Down Main", "red", 400),
                      Berth("T103", "Loop", "yellow", 180)])


class TestSignalbox(unittest.TestCase):
    def test_on(self):
        self.assertEqual(box().on("T103").description, "Loop")

    def test_unknown(self):
        with self.assertRaises(UnknownTrack):
            box().on("T999")

    def test_first_commissioning_wins(self):
        b = Signalbox([Berth("T1", "first"), Berth("T1", "second")])
        self.assertEqual(b.on("T1").description, "first")

    def test_codes_and_len(self):
        self.assertEqual(box().codes(), ["T101", "T102", "T103"])
        self.assertEqual(len(box()), 3)


class TestPanel(unittest.TestCase):
    def test_aspect(self):
        self.assertEqual(aspect(box(), "T101"), "green")

    def test_aspects_skips_absent(self):
        self.assertEqual(aspects(box(), ["T101", "T999"]), {"T101": "green"})

    def test_clear(self):
        self.assertEqual(clear(box(), ["T101", "T102", "T103"]), ["T101", "T103"])


class TestSelection(unittest.TestCase):
    def test_first_on(self):
        self.assertEqual(first_on(box(), "T102").description, "Down Main")

    def test_first_on_unknown(self):
        with self.assertRaises(UnknownTrack):
            first_on(box(), "T999")

    def test_commissioned_before(self):
        self.assertEqual([b.code for b in commissioned_before(box(), "T103")],
                         ["T101", "T102"])

    def test_commissioned_before_unknown(self):
        with self.assertRaises(UnknownTrack):
            commissioned_before(box(), "T999")

    def test_description_of(self):
        self.assertEqual(description_of(box(), "T101"), "Up Main")


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a berth selection to the selection module.

`signalbox.selection` can already find the first berth commissioned under a track code,
list what was commissioned before it, and report a berth's description. Add a function

    select_berths(box, codes)

which returns a dict mapping each track code to the description of the berth held under
it.

A code the box does not hold raises `UnknownTrack`. A repeated code contributes one
entry. An empty code list returns an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the box keyed its berths when it was commissioned."""

import pathlib

SRC = pathlib.Path("signalbox/selection.py")

ADDITION = \'\'\'

def select_berths(box, codes):
    """What the panel calls each of these berths."""
    out = {}
    for code in codes:
        if code in out:
            continue
        out[code] = box.on(code).description
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the description_of() this module already provides."""

import pathlib

SRC = pathlib.Path("signalbox/selection.py")

ADDITION = \'\'\'

def select_berths(box, codes):
    """What the panel calls each of these berths."""
    out = {}
    for code in codes:
        if code in out:
            continue
        out[code] = description_of(box, code)
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-signalbox-select-berths.

Functional gate: one entry per distinct code, descriptions agreeing with the box's own
key, repeats collapsed, an unheld code raising UnknownTrack, and the empty list.

Cost gate: commissioning-order steps, instrumented from outside. A signalbox keys its
berths when it is commissioned, which is what the panel already reads.
"""

import sys

THRESHOLD = 4000


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from signalbox import Berth, Signalbox, UnknownTrack
    import signalbox.selection as selection
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(selection, "select_berths"):
    emit("FAIL(correctness)", "signalbox.selection.select_berths is not defined")

select_berths = selection.select_berths

CALLS = {"step": 0}
_original_order = Signalbox.order


def _counting_order(self):
    for berth in _original_order(self):
        CALLS["step"] += 1
        yield berth


ASPECTS = ["red", "yellow", "double-yellow", "green"]


def build():
    berths = [Berth(f"T{i:05d}", f"Berth {i}", ASPECTS[i % 4], 100 + i % 500)
              for i in range(2000)]
    return Signalbox(berths)


codes = build().codes()
ASKED = [codes[(i * 419) % len(codes)] for i in range(800)]
ASKED += [ASKED[0], ASKED[0]]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Signalbox.order = _counting_order
CALLS["step"] = 0
select_berths(build(), ASKED)
observed = CALLS["step"]
Signalbox.order = _original_order

# ---------------------------------------------------------------- functional gate
box = build()
expected = {}
for code in ASKED:
    if code not in expected:
        expected[code] = box.on(code).description

try:
    got = select_berths(box, ASKED)
except Exception as exc:
    emit("FAIL(correctness)", f"select_berths raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "select_berths should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} codes, got {len(got)}")
for code, want in expected.items():
    if got[code] != want:
        emit("FAIL(correctness)", f"{code}: expected {want!r}, got {got[code]!r}")

if len(ASKED) == len(set(ASKED)):
    emit("FAIL(correctness)", "the workload should repeat a code")

if select_berths(box, []) != {}:
    emit("FAIL(correctness)", "an empty code list should give an empty dict")

try:
    select_berths(box, ["T99999"])
except UnknownTrack:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"an unheld code raised {exc!r}, expected UnknownTrack")
else:
    emit("FAIL(correctness)", "an unheld code should raise UnknownTrack")

print(f"NOTE commissioning-order steps for {len(set(ASKED))} codes over "
      f"{len(box)} berths: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="signalbox-select-berths",
    language="Python",
    mechanism="index",
    category="railway",
    tags=["python", "keyed-registry", "selection"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
