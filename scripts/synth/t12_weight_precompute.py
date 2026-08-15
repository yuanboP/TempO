"""perfprep-weight-precompute -- v5.

`weights.select(backends, draw)` reads as one operation. What it does is build the
cumulative table and then resolve the draw against it, and building the table walks
every backend.

The balancer keeps a table across draws, rebuilding it only when the backend set
changes -- that is what `Balancer.table` is for, and pick() is its consumer.

The feature goes in plan.py, which knows weights only through `select`.

The oracle counts table builds, instrumented from outside.
"""
REPO = {}

REPO["balancer/__init__.py"] = '''
"""A weighted load balancer."""

from .balancer import Balancer, NoBackends
from .weights import Backend

__all__ = ["Balancer", "NoBackends", "Backend"]
'''

REPO["balancer/weights.py"] = '''
"""Weight tables."""


class Backend:
    """One backend and its share."""

    def __init__(self, name, weight=1):
        self.name = name
        self.weight = weight

    def __repr__(self):
        return f"Backend({self.name!r}, {self.weight})"


def cumulative(backends):
    """(names, running totals, total) for a set of backends."""
    names = []
    running = []
    total = 0
    for backend in backends:
        total += backend.weight
        names.append(backend.name)
        running.append(total)
    return names, running, total


def resolve(table, draw):
    """The backend whose range contains this draw."""
    names, running, total = table
    if total == 0:
        return None
    point = draw % total
    for name, edge in zip(names, running):
        if point < edge:
            return name
    return names[-1]


def select(backends, draw):
    """The backend a draw lands on."""
    return resolve(cumulative(backends), draw)
'''

REPO["balancer/balancer.py"] = '''
"""The balancer."""

from .weights import Backend, cumulative, resolve


class NoBackends(RuntimeError):
    """Raised when a selection is attempted with nothing to select from."""


class Balancer:
    """Backends, and the table draws are resolved against."""

    def __init__(self):
        self.backends = []
        self.table = cumulative([])
        self.cursor = 0

    def add(self, name, weight=1):
        self.backends.append(Backend(name, weight))
        self.table = cumulative(self.backends)
        return self.backends[-1]

    def remove(self, name):
        self.backends = [b for b in self.backends if b.name != name]
        self.table = cumulative(self.backends)

    def names(self):
        return [backend.name for backend in self.backends]

    def pick(self):
        """The next backend in weighted rotation."""
        if not self.backends:
            raise NoBackends("nothing to pick from")
        chosen = resolve(self.table, self.cursor)
        self.cursor += 1
        return chosen
'''

REPO["balancer/plan.py"] = '''
"""Capacity planning."""

from .weights import select


def share_of(backends, name):
    """What fraction of draws a backend should take."""
    total = sum(backend.weight for backend in backends)
    if not total:
        return 0.0
    for backend in backends:
        if backend.name == name:
            return backend.weight / total
    return 0.0


def busiest(backends):
    """The backend with the largest share."""
    return max(backends, key=lambda backend: backend.weight).name


def landing(backends, draw):
    """Where one draw lands."""
    return select(backends, draw)
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_balancer.py"] = '''
import unittest

from balancer import Balancer, NoBackends
from balancer.plan import busiest, landing, share_of
from balancer.weights import Backend, cumulative, resolve, select


def backends():
    return [Backend("a", 1), Backend("b", 3)]


class TestWeights(unittest.TestCase):
    def test_cumulative(self):
        names, running, total = cumulative(backends())
        self.assertEqual(names, ["a", "b"])
        self.assertEqual(running, [1, 4])
        self.assertEqual(total, 4)

    def test_resolve(self):
        table = cumulative(backends())
        self.assertEqual(resolve(table, 0), "a")
        self.assertEqual(resolve(table, 1), "b")

    def test_select(self):
        self.assertEqual(select(backends(), 3), "b")

    def test_empty(self):
        self.assertIsNone(resolve(cumulative([]), 0))


class TestBalancer(unittest.TestCase):
    def test_rotation(self):
        b = Balancer()
        b.add("a", 1)
        b.add("b", 3)
        self.assertEqual([b.pick() for _ in range(4)], ["a", "b", "b", "b"])

    def test_remove(self):
        b = Balancer()
        b.add("a")
        b.add("b")
        b.remove("a")
        self.assertEqual(b.names(), ["b"])

    def test_no_backends(self):
        with self.assertRaises(NoBackends):
            Balancer().pick()


class TestPlan(unittest.TestCase):
    def test_share(self):
        self.assertEqual(share_of(backends(), "b"), 0.75)

    def test_busiest(self):
        self.assertEqual(busiest(backends()), "b")

    def test_landing(self):
        self.assertEqual(landing(backends(), 0), "a")


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a draw simulation to capacity planning.

`balancer.plan` can already report a backend's share, which backend is busiest, and
where one draw lands. Add a function

    simulate(backends, draws)

which returns a dict mapping each backend name to how many of `draws` land on it.

Every backend gets an entry, with zero where nothing lands on it. A draw lands where
`landing(backends, draw)` says it does. An empty draw list gives every backend zero.
With no backends at all the result is an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: build the table once, resolve every draw against it."""

import pathlib

SRC = pathlib.Path("balancer/plan.py")

ADDITION = \'\'\'

def simulate(backends, draws):
    """How many draws land on each backend."""
    from .weights import cumulative, resolve

    counts = {backend.name: 0 for backend in backends}
    if not counts:
        return counts
    table = cumulative(backends)
    for draw in draws:
        landed = resolve(table, draw)
        if landed is not None:
            counts[landed] += 1
    return counts
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: ask where each draw lands, one draw at a time."""

import pathlib

SRC = pathlib.Path("balancer/plan.py")

ADDITION = \'\'\'

def simulate(backends, draws):
    """How many draws land on each backend."""
    counts = {backend.name: 0 for backend in backends}
    for draw in draws:
        landed = landing(backends, draw)
        if landed is not None:
            counts[landed] += 1
    return counts
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-weight-precompute.

Functional gate: the counts, checked against landing() draw by draw; every backend
present; the empty draw list; no backends at all.

Cost gate: table builds, instrumented from outside.
"""

import sys
import types

THRESHOLD = 10


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    import balancer.plan as plan
    import balancer.weights as weights
    from balancer.weights import Backend
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(plan, "simulate"):
    emit("FAIL(correctness)", "balancer.plan.simulate is not defined")

simulate = plan.simulate

CALLS = {"build": 0}


def instrument(module, attribute, key):
    """Wrap a module function, rebinding everyone who imported it by name."""
    original = getattr(module, attribute)

    def wrapper(*args, **kwargs):
        CALLS[key] += 1
        return original(*args, **kwargs)

    setattr(module, attribute, wrapper)
    for loaded in list(sys.modules.values()):
        if isinstance(loaded, types.ModuleType) and getattr(loaded, attribute, None) is original:
            setattr(loaded, attribute, wrapper)


def build():
    return [Backend(f"host-{i}", 1 + (i % 5)) for i in range(40)]


BACKENDS = build()
DRAWS = [(i * 37) % 5000 for i in range(500)]

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
backends2 = build()
instrument(weights, "cumulative", "build")
CALLS["build"] = 0
simulate(backends2, DRAWS)
observed = CALLS["build"]

# ---------------------------------------------------------------- functional gate
expected = {backend.name: 0 for backend in BACKENDS}
for draw in DRAWS:
    expected[plan.landing(BACKENDS, draw)] += 1

try:
    got = simulate(BACKENDS, DRAWS)
except Exception as exc:
    emit("FAIL(correctness)", f"simulate raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "simulate should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", "every backend should have an entry")
for name, want in expected.items():
    if got[name] != want:
        emit("FAIL(correctness)", f"{name}: expected {want}, got {got[name]}")

if sum(got.values()) != len(DRAWS):
    emit("FAIL(correctness)", "every draw should land somewhere")
if len({name for name, n in expected.items() if n}) < 5:
    emit("FAIL(correctness)", "the workload should spread over many backends")

blank = simulate(BACKENDS, [])
if set(blank) != set(expected) or any(blank.values()):
    emit("FAIL(correctness)", "an empty draw list should give every backend zero")
if simulate([], DRAWS) != {}:
    emit("FAIL(correctness)", "no backends should give an empty dict")

print(f"NOTE table builds for {len(DRAWS)} draws over {len(backends2)} backends: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="weight-precompute",
    language="Python",
    mechanism="precompute",
    category="load-balancing",
    tags=["python", "load-balancing", "precompute"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
