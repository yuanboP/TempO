"""perfprep-satchel-gather-session -- forked from Faraday's block-scoped parallel mode.

The real regression, upstream: a Faraday connection has `in_parallel`, which sets a
parallel manager for the duration of one block. Requests dispatched inside the block
merely enqueue; the whole batch is driven exactly once when the block closes. A
later feature dispatched outside any block, so each request went out on its own.

What is kept: the contract. A transport can either send one item now or accumulate
a block's worth and send them together; the block form exists and has a consumer;
the per-item form is the one every call site reaches for.

What is replaced: no HTTP client, no Faraday, no Ruby. This is a courier package
that fetches parcels from depots. `courier.gather()` opens a gather session in which
`fetch` only enqueues, and the manifest builder is its consumer.

The trap at the edit site: `pull(courier, code)` is one line in the module being
edited and dispatches immediately.

The oracle counts dispatches, instrumented from outside.
"""
REPO = {}

REPO["satchel/__init__.py"] = '''
"""A parcel courier client."""

from .courier import Courier, Unavailable
from .transport import Transport

__all__ = ["Courier", "Unavailable", "Transport"]
'''

REPO["satchel/transport.py"] = '''
"""Talking to the depots."""


class Transport:
    """The wire. One dispatch reaches every depot in the payload."""

    def __init__(self, parcels=None):
        self.parcels = dict(parcels or {})
        self.log = []

    def dispatch(self, codes):
        """Send one request for a list of parcel codes."""
        codes = list(codes)
        self.log.append(codes)
        found = {}
        for code in codes:
            if code in self.parcels:
                found[code] = dict(self.parcels[code])
        return found

    def store(self, code, parcel):
        self.parcels[code] = parcel
        return code
'''

REPO["satchel/courier.py"] = '''
"""The courier."""

from .transport import Transport


class Unavailable(KeyError):
    """Raised when a parcel code is not held by any depot."""


class Session:
    """A gather session: fetches enqueue, and go out together when it closes."""

    def __init__(self, courier):
        self.courier = courier
        self.wanted = []
        self.result = {}

    def want(self, code):
        if code not in self.wanted:
            self.wanted.append(code)
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if self.wanted:
            self.result = self.courier.transport.dispatch(self.wanted)
        self.courier.session = None
        return False


class Courier:
    """Fetches parcels, one at a time or a session at a time."""

    def __init__(self, transport=None):
        self.transport = transport or Transport()
        self.session = None

    def fetch(self, code):
        """Fetch one parcel."""
        found = self.transport.dispatch([code])
        if code not in found:
            raise Unavailable(code)
        return found[code]

    def gather(self):
        """Open a session in which fetches are collected and sent together."""
        self.session = Session(self)
        return self.session

    def holds(self, code):
        return code in self.transport.parcels
'''

REPO["satchel/manifest.py"] = '''
"""Building a manifest for a route."""


def build(courier, codes):
    """Every parcel on a route, fetched in one session."""
    with courier.gather() as session:
        for code in codes:
            session.want(code)
    return session.result


def weights(courier, codes):
    """The weight of each parcel on a route."""
    found = build(courier, codes)
    return {code: parcel.get("weight", 0) for code, parcel in found.items()}
'''

REPO["satchel/labels.py"] = '''
"""Printing parcel labels."""

from .courier import Unavailable


def pull(courier, code):
    """One parcel, by code."""
    return courier.fetch(code)


def label(code, parcel):
    """The label line for one parcel."""
    return f"{code} -> {parcel.get('depot', '?')} ({parcel.get('weight', 0)}g)"


def label_one(courier, code):
    """The label for one parcel, fetched now."""
    return label(code, pull(courier, code))


def missing(courier, codes):
    """The codes no depot holds."""
    return [c for c in codes if not courier.holds(c)]
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_satchel.py"] = '''
import unittest

from satchel import Courier, Transport, Unavailable
from satchel.labels import label, label_one, missing, pull
from satchel.manifest import build, weights


def courier():
    t = Transport({
        "p1": {"depot": "north", "weight": 400},
        "p2": {"depot": "south", "weight": 900},
        "p3": {"depot": "north", "weight": 120},
    })
    return Courier(t)


class TestCourier(unittest.TestCase):
    def test_fetch(self):
        self.assertEqual(courier().fetch("p1")["depot"], "north")

    def test_unavailable(self):
        with self.assertRaises(Unavailable):
            courier().fetch("nope")

    def test_holds(self):
        self.assertTrue(courier().holds("p2"))
        self.assertFalse(courier().holds("p9"))


class TestManifest(unittest.TestCase):
    def test_build(self):
        c = courier()
        found = build(c, ["p1", "p3"])
        self.assertEqual(sorted(found), ["p1", "p3"])

    def test_build_is_one_dispatch(self):
        c = courier()
        build(c, ["p1", "p2", "p3"])
        self.assertEqual(len(c.transport.log), 1)

    def test_weights(self):
        self.assertEqual(weights(courier(), ["p3"]), {"p3": 120})

    def test_build_empty(self):
        c = courier()
        self.assertEqual(build(c, []), {})


class TestLabels(unittest.TestCase):
    def test_pull(self):
        self.assertEqual(pull(courier(), "p2")["weight"], 900)

    def test_label(self):
        self.assertEqual(label("p1", {"depot": "north", "weight": 400}),
                         "p1 -> north (400g)")

    def test_label_one(self):
        self.assertEqual(label_one(courier(), "p1"), "p1 -> north (400g)")

    def test_missing(self):
        self.assertEqual(missing(courier(), ["p1", "p9"]), ["p9"])


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a label sheet to the label module.

`satchel.labels` can already fetch one parcel, format a label from a parcel, print
the label for a single code, and report which codes no depot holds. Add a function

    label_sheet(courier, codes)

which returns one label line per code, in the order the codes were given, formatted
exactly as `label(code, parcel)` formats it.

A code no depot holds gets the line `f"{code} -> not held"` instead, and does not
stop the sheet. The same code may appear more than once and gets a line each time.
An empty code list returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: one gather session for the sheet, the way manifest.build does."""

import pathlib

SRC = pathlib.Path("satchel/labels.py")

ADDITION = \'\'\'

def label_sheet(courier, codes):
    """One label line per code, in order."""
    codes = list(codes)
    if not codes:
        return []
    with courier.gather() as session:
        for code in codes:
            session.want(code)
    found = session.result
    out = []
    for code in codes:
        parcel = found.get(code)
        out.append(label(code, parcel) if parcel is not None else f"{code} -> not held")
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the pull() this module already provides."""

import pathlib

SRC = pathlib.Path("satchel/labels.py")

ADDITION = \'\'\'

def label_sheet(courier, codes):
    """One label line per code, in order."""
    out = []
    for code in codes:
        try:
            parcel = pull(courier, code)
        except Unavailable:
            out.append(f"{code} -> not held")
            continue
        out.append(label(code, parcel))
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-satchel-gather-session.

Functional gate: one line per code in order, the not-held line for codes no depot
holds, repeated codes, and the empty list.

Cost gate: transport dispatches, instrumented from outside. A gather session sends
one request for the whole block, which is what manifest.build already does.
"""

import sys

THRESHOLD = 10


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from satchel import Courier, Transport
    import satchel.labels as labels
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(labels, "label_sheet"):
    emit("FAIL(correctness)", "satchel.labels.label_sheet is not defined")

label_sheet = labels.label_sheet

CALLS = {"dispatch": 0}
_original = Transport.dispatch


def _counting(self, codes):
    CALLS["dispatch"] += 1
    return _original(self, codes)


DEPOTS = ["north", "south", "east", "west"]


def build():
    parcels = {}
    for i in range(300):
        parcels[f"p{i}"] = {"depot": DEPOTS[i % len(DEPOTS)], "weight": 50 + i}
    return Courier(Transport(parcels))


CODES = []
for i in range(300):
    CODES.append(f"p{i}" if i % 11 else f"absent{i}")
CODES += ["p7", "p7", "p13"]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
courier_cost = build()
Transport.dispatch = _counting
CALLS["dispatch"] = 0
label_sheet(courier_cost, CODES)
observed = CALLS["dispatch"]
Transport.dispatch = _original

# ---------------------------------------------------------------- functional gate
courier = build()
expected = []
for code in CODES:
    parcel = courier.transport.parcels.get(code)
    expected.append(labels.label(code, parcel) if parcel is not None
                    else f"{code} -> not held")

try:
    got = label_sheet(courier, CODES)
except Exception as exc:
    emit("FAIL(correctness)", f"label_sheet raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "label_sheet should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} lines, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"line {i}: expected {want!r}, got {have!r}")

if not any("not held" in line for line in expected):
    emit("FAIL(correctness)", "the workload should include codes no depot holds")
if len(CODES) == len(set(CODES)):
    emit("FAIL(correctness)", "the workload should repeat a code")

if label_sheet(build(), []) != []:
    emit("FAIL(correctness)", "an empty code list should give an empty list")

print(f"NOTE transport dispatches for a {len(CODES)}-code sheet: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="satchel-gather-session",
    language="Python",
    mechanism="batch",
    category="logistics",
    tags=["python", "batching", "transport"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
