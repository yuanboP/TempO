"""perfprep-lockgate-run-permits -- forked from Phoenix's pipe_through pipeline compile.

The real regression, upstream: a Phoenix router compiles each named pipeline once, at
module definition, into a single function; `pipe_through` then invokes the compiled
form per request. The feature widened `pipe_through/1` to accept every plug form
developers use, and the obvious implementation resolved each entry to a callable on
every request instead of resolving once when the pipeline was declared.

What is kept: the contract. Resolving a stage to something callable is the expensive
step, it is done once when the pipeline is declared and the resolved form is kept, an
existing path runs the resolved form, and a feature that resolves per run pays
resolutions x runs.

What is replaced: no Phoenix, no routers, no Elixir. This is an access-control package.
A `Gate` declares a sequence of checks; declaring resolves each check once. The
admissions path runs the declared gate.

The trap at the edit site: `resolve(step)` is already in the module being edited and
turns one step into a callable -- correctly, because `describe(step)` next to it must
work on a step that belongs to no gate.

The oracle counts step resolutions, instrumented from outside.
"""
REPO = {}

REPO["lockgate/__init__.py"] = '''
"""An access-control package."""

from .gate import Gate, Denied, UnknownStep

__all__ = ["Gate", "Denied", "UnknownStep"]
'''

REPO["lockgate/steps.py"] = '''
"""The forms a check can take."""


class UnknownStep(ValueError):
    """Raised for a step the package cannot turn into a check."""


class Check:
    """A named check with its own settings."""

    def __init__(self, name, fn, settings=None):
        self.name = name
        self.fn = fn
        self.settings = dict(settings or {})

    def run(self, request):
        return self.fn(request, self.settings)


REGISTRY = {}


def register(name, fn):
    REGISTRY[name] = fn
    return name


def build(step):
    """Turn one declared step into a Check.

    A step is a name, a (name, settings) pair, a bare callable, or a
    (callable, settings) pair. Working out which, and looking a name up in the
    registry, is what this does.
    """
    settings = {}
    if isinstance(step, tuple):
        if len(step) != 2:
            raise UnknownStep(f"a step pair must be (step, settings): {step!r}")
        step, settings = step
    if callable(step):
        return Check(getattr(step, "__name__", "anonymous"), step, settings)
    if isinstance(step, str):
        fn = REGISTRY.get(step)
        if fn is None:
            raise UnknownStep(step)
        return Check(step, fn, settings)
    raise UnknownStep(repr(step))
'''

REPO["lockgate/gate.py"] = '''
"""Gates."""

from .steps import UnknownStep, build


class Denied(Exception):
    """Raised when a check turns a request away."""

    def __init__(self, step):
        super().__init__(f"denied at {step}")
        self.step = step


class Gate:
    """A declared sequence of checks.

    Declaring a gate resolves every step; the resolved checks are what it keeps.
    """

    def __init__(self, name, steps):
        self.name = name
        self.declared = list(steps)
        self.checks = [build(step) for step in self.declared]

    def admit(self, request):
        """Run the gate over one request."""
        for check in self.checks:
            if not check.run(request):
                raise Denied(check.name)
        return request

    def names(self):
        return [check.name for check in self.checks]

    def __len__(self):
        return len(self.checks)
'''

REPO["lockgate/admissions.py"] = '''
"""The admissions path."""

from .gate import Denied


def admit_all(gate, requests):
    """Run one declared gate over a queue of requests."""
    out = []
    for request in requests:
        try:
            gate.admit(request)
        except Denied:
            continue
        out.append(request)
    return out


def turned_away(gate, requests):
    """Which step turned each refused request away, in order."""
    out = []
    for request in requests:
        try:
            gate.admit(request)
        except Denied as denied:
            out.append((request["id"], denied.step))
    return out
'''

REPO["lockgate/inspect.py"] = '''
"""Looking at steps on their own."""

from .steps import UnknownStep, build


def resolve(step):
    """The check one declared step turns into."""
    return build(step)


def describe(step):
    """What a step is, without any gate."""
    check = resolve(step)
    settings = ",".join(f"{k}={v}" for k, v in sorted(check.settings.items()))
    return f"{check.name}({settings})" if settings else check.name


def declares(step, setting):
    """Whether a step carries a setting."""
    return setting in resolve(step).settings
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_lockgate.py"] = '''
import unittest

from lockgate import Denied, Gate, UnknownStep
from lockgate.admissions import admit_all, turned_away
from lockgate.inspect import declares, describe, resolve
from lockgate.steps import register


register("signed_in", lambda r, s: r.get("user") is not None)
register("has_role", lambda r, s: r.get("role") in s.get("roles", ["admin"]))
register("fresh", lambda r, s: r.get("age", 0) <= s.get("max_age", 60))


def gate():
    return Gate("front", ["signed_in", ("has_role", {"roles": ["admin", "editor"]}),
                          lambda r, s: r.get("id") is not None])


def requests():
    return [{"id": 1, "user": "ada", "role": "admin", "age": 10},
            {"id": 2, "user": None, "role": "admin", "age": 10},
            {"id": 3, "user": "bo", "role": "guest", "age": 10}]


class TestSteps(unittest.TestCase):
    def test_name_step(self):
        self.assertEqual(resolve("signed_in").name, "signed_in")

    def test_pair_step(self):
        check = resolve(("has_role", {"roles": ["x"]}))
        self.assertEqual(check.settings["roles"], ["x"])

    def test_callable_step(self):
        self.assertTrue(resolve(lambda r, s: True).run({}))

    def test_unknown_step(self):
        with self.assertRaises(UnknownStep):
            resolve("nope")
        with self.assertRaises(UnknownStep):
            resolve(("a", "b", "c"))


class TestGate(unittest.TestCase):
    def test_admit(self):
        self.assertEqual(gate().admit(requests()[0])["id"], 1)

    def test_denied(self):
        with self.assertRaises(Denied):
            gate().admit(requests()[1])

    def test_names_and_len(self):
        self.assertEqual(gate().names()[:2], ["signed_in", "has_role"])
        self.assertEqual(len(gate()), 3)


class TestAdmissions(unittest.TestCase):
    def test_admit_all(self):
        self.assertEqual([r["id"] for r in admit_all(gate(), requests())], [1])

    def test_turned_away(self):
        self.assertEqual(turned_away(gate(), requests()),
                         [(2, "signed_in"), (3, "has_role")])


class TestInspect(unittest.TestCase):
    def test_describe(self):
        self.assertEqual(describe("signed_in"), "signed_in")
        self.assertTrue(describe(("fresh", {"max_age": 5})).startswith("fresh(max_age=5"))

    def test_declares(self):
        self.assertTrue(declares(("fresh", {"max_age": 5}), "max_age"))
        self.assertFalse(declares("fresh", "max_age"))


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a permit run to the inspect module.

`lockgate.inspect` can already resolve one declared step, describe a step, and say
whether a step carries a setting. Add a function

    run_permits(steps, requests)

which runs a declared sequence of steps over a queue of requests and returns, for each
request in the order given, either `None` if every step admitted it or the name of the
first step that turned it away.

The steps arrive in whatever declared forms the package accepts. An empty request queue
returns an empty list; an empty step sequence admits everything. A step the package
cannot resolve raises `UnknownStep`, and it raises even when the queue is empty.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: declaring a gate resolves the steps once."""

import pathlib

SRC = pathlib.Path("lockgate/inspect.py")

ADDITION = \'\'\'

def run_permits(steps, requests):
    """Which step, if any, turns each request away."""
    from .gate import Denied, Gate

    gate = Gate("permits", steps)
    out = []
    for request in requests:
        try:
            gate.admit(request)
        except Denied as denied:
            out.append(denied.step)
            continue
        out.append(None)
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: over the resolve() this module already provides."""

import pathlib

SRC = pathlib.Path("lockgate/inspect.py")

ADDITION = \'\'\'

def run_permits(steps, requests):
    """Which step, if any, turns each request away."""
    steps = list(steps)
    for step in steps:
        resolve(step)
    out = []
    for request in requests:
        refused = None
        for step in steps:
            check = resolve(step)
            if not check.run(request):
                refused = check.name
                break
        out.append(refused)
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-lockgate-run-permits.

Functional gate: the first refusing step per request in order, None where every step
admits, the empty queue, the empty step sequence, and an unresolvable step -- including
when the queue is empty.

Cost gate: step resolutions, instrumented from outside. Declaring a gate resolves every
step once and keeps the resolved checks, which is what the admissions path already runs.
"""

import sys

THRESHOLD = 40


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from lockgate import Gate, UnknownStep
    import lockgate.inspect as inspect_mod
    import lockgate.steps as steps_mod
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(inspect_mod, "run_permits"):
    emit("FAIL(correctness)", "lockgate.inspect.run_permits is not defined")

run_permits = inspect_mod.run_permits

CALLS = {"build": 0}
_original_build = steps_mod.build


def _counting_build(step):
    CALLS["build"] += 1
    return _original_build(step)


def instrument(on):
    """Rebind build everywhere it was imported by name."""
    import types
    target = _counting_build if on else _original_build
    steps_mod.build = target
    for loaded in list(sys.modules.values()):
        if isinstance(loaded, types.ModuleType) and getattr(loaded, "build", None) in (
                _original_build, _counting_build):
            setattr(loaded, "build", target)


steps_mod.register("signed_in", lambda r, s: r.get("user") is not None)
steps_mod.register("has_role", lambda r, s: r.get("role") in s.get("roles", ["admin"]))
steps_mod.register("fresh", lambda r, s: r.get("age", 0) <= s.get("max_age", 60))

STEPS = ["signed_in",
         ("has_role", {"roles": ["admin", "editor"]}),
         lambda r, s: r.get("id") is not None,
         ("fresh", {"max_age": 30}),
         lambda r, s: r.get("id", 0) % 97 != 0]

REQUESTS = []
for i in range(900):
    REQUESTS.append({"id": i + 1,
                     "user": None if i % 11 == 0 else f"u{i}",
                     "role": "guest" if i % 7 == 0 else "editor",
                     "age": 90 if i % 13 == 0 else 5})

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
instrument(True)
CALLS["build"] = 0
run_permits(STEPS, REQUESTS)
observed = CALLS["build"]
instrument(False)

# ---------------------------------------------------------------- functional gate
gate = Gate("expected", STEPS)
expected = []
for request in REQUESTS:
    refused = None
    for check in gate.checks:
        if not check.run(request):
            refused = check.name
            break
    expected.append(refused)

try:
    got = run_permits(STEPS, REQUESTS)
except Exception as exc:
    emit("FAIL(correctness)", f"run_permits raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "run_permits should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} results, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"request {i}: expected {want!r}, got {have!r}")

if not any(v is None for v in expected):
    emit("FAIL(correctness)", "the workload should admit some requests")
if len({v for v in expected if v is not None}) < 3:
    emit("FAIL(correctness)", "the workload should be refused at several different steps")

if run_permits(STEPS, []) != []:
    emit("FAIL(correctness)", "an empty queue should give an empty list")
if run_permits([], REQUESTS[:3]) != [None, None, None]:
    emit("FAIL(correctness)", "an empty step sequence should admit everything")

for queue in (REQUESTS[:3], []):
    try:
        run_permits(["never-registered"], queue)
    except UnknownStep:
        pass
    except Exception as exc:
        emit("FAIL(correctness)", f"an unresolvable step raised {exc!r}")
    else:
        emit("FAIL(correctness)",
             f"an unresolvable step should raise UnknownStep (queue of {len(queue)})")

print(f"NOTE step resolutions for {len(STEPS)} steps over {len(REQUESTS)} requests: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="lockgate-run-permits",
    language="Python",
    mechanism="precompute",
    category="access-control",
    tags=["python", "pipeline", "declaration-time-compile"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
