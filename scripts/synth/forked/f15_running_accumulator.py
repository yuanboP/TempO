"""perfprep-slipway-ferry-traffic -- forked from the NATS server's traffic counters.

The real regression, upstream: the NATS server accumulates in/out message and byte
totals as traffic passes, per connection kind, and `/varz` reports the accumulators.
The feature asked for the same totals restricted to ordinary client connections, and
the obvious implementation walked the connection registry adding up per-connection
figures -- recomputing on every scrape what the hot path was already accumulating, and
losing disconnected clients along the way.

What is kept: the contract. Totals are accumulated as events happen, kept per category,
and survive the thing that produced them going away; an existing reporting path reads
the accumulators; a feature that adds up the log recomputes them.

What is replaced: no NATS, no monitoring endpoint, no Go. This is a ferry-terminal
package. A `Terminal` accumulates per-category totals as movements are recorded and
keeps an audit journal beside them; the status page is the accumulator's consumer.

The trap at the edit site: `replay(terminal)` is already in the module being edited and
walks the journal -- correctly, because `first_crossing(terminal, vessel)` next to it
can only be answered from the journal.

The oracle counts journal steps, instrumented from outside.
"""
REPO = {}

REPO["slipway/__init__.py"] = '''
"""A ferry-terminal package."""

from .terminal import Terminal, Movement, UnknownKind

__all__ = ["Terminal", "Movement", "UnknownKind"]
'''

REPO["slipway/terminal.py"] = '''
"""The terminal."""

KINDS = ("ferry", "foot-ferry", "freight", "tug", "service")


class UnknownKind(ValueError):
    """Raised for a vessel kind the terminal does not berth."""


class Movement:
    """One recorded movement."""

    def __init__(self, at, vessel, kind, direction, passengers, tonnes):
        self.at = at
        self.vessel = vessel
        self.kind = kind
        self.direction = direction
        self.passengers = passengers
        self.tonnes = tonnes

    def __repr__(self):
        return f"Movement({self.at}, {self.vessel!r}, {self.direction})"


class Terminal:
    """Movements, with the totals accumulated as they are recorded."""

    def __init__(self):
        self.journal = []
        self.totals = {kind: {"in_sailings": 0, "in_passengers": 0,
                              "out_sailings": 0, "out_passengers": 0}
                       for kind in KINDS}
        self.berthed = {}

    def record(self, movement):
        """Record a movement and roll it into the totals."""
        if movement.kind not in self.totals:
            raise UnknownKind(movement.kind)
        self.journal.append(movement)
        bucket = self.totals[movement.kind]
        if movement.direction == "in":
            bucket["in_sailings"] += 1
            bucket["in_passengers"] += movement.passengers
            self.berthed[movement.vessel] = movement.at
        else:
            bucket["out_sailings"] += 1
            bucket["out_passengers"] += movement.passengers
            self.berthed.pop(movement.vessel, None)
        return movement

    def walk(self):
        """Every recorded movement, in the order it happened."""
        for movement in self.journal:
            yield movement

    def totals_for(self, kind):
        """The totals accumulated for one kind of vessel."""
        try:
            return dict(self.totals[kind])
        except KeyError:
            raise UnknownKind(kind) from None

    def alongside(self):
        return list(self.berthed)

    def __len__(self):
        return len(self.journal)
'''

REPO["slipway/status.py"] = '''
"""The status page."""

from .terminal import KINDS


def status(terminal):
    """Everything the status page reports."""
    out = {"movements": len(terminal), "alongside": len(terminal.alongside())}
    for kind in KINDS:
        totals = terminal.totals_for(kind)
        for field, value in totals.items():
            out[f"{kind}_{field}"] = value
    return out


def busiest_kind(terminal):
    """Which kind of vessel moved most."""
    best = None
    for kind in KINDS:
        totals = terminal.totals_for(kind)
        moved = totals["in_sailings"] + totals["out_sailings"]
        if best is None or moved > best[1]:
            best = (kind, moved)
    return best[0]
'''

REPO["slipway/audit.py"] = '''
"""Auditing the journal."""


def replay(terminal, kind=None):
    """Every recorded movement, optionally narrowed to one kind of vessel."""
    return [m for m in terminal.walk() if kind is None or m.kind == kind]


def first_crossing(terminal, vessel):
    """When a vessel first moved."""
    for movement in terminal.walk():
        if movement.vessel == vessel:
            return movement.at
    return None


def vessels(terminal, kind=None):
    """Which vessels appear in the journal, in first-seen order."""
    seen = []
    for movement in replay(terminal, kind):
        if movement.vessel not in seen:
            seen.append(movement.vessel)
    return seen
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_slipway.py"] = '''
import unittest

from slipway import Movement, Terminal, UnknownKind
from slipway.audit import first_crossing, replay, vessels
from slipway.status import busiest_kind, status


def terminal():
    t = Terminal()
    t.record(Movement(1, "Solent", "ferry", "in", 120, 0))
    t.record(Movement(2, "Hauler", "freight", "in", 3, 900))
    t.record(Movement(4, "Solent", "ferry", "out", 98, 0))
    t.record(Movement(6, "Nip", "tug", "in", 2, 0))
    t.record(Movement(8, "Skiff", "foot-ferry", "in", 40, 0))
    return t


class TestTerminal(unittest.TestCase):
    def test_totals(self):
        self.assertEqual(terminal().totals_for("ferry")["in_passengers"], 120)
        self.assertEqual(terminal().totals_for("ferry")["out_sailings"], 1)

    def test_totals_survive_departure(self):
        t = terminal()
        self.assertNotIn("Solent", t.alongside())
        self.assertEqual(t.totals_for("ferry")["in_sailings"], 1)

    def test_unknown_kind(self):
        with self.assertRaises(UnknownKind):
            Terminal().record(Movement(1, "X", "submarine", "in", 0, 0))
        with self.assertRaises(UnknownKind):
            Terminal().totals_for("submarine")

    def test_len_and_alongside(self):
        self.assertEqual(len(terminal()), 5)
        self.assertEqual(sorted(terminal().alongside()), ["Hauler", "Nip", "Skiff"])


class TestStatus(unittest.TestCase):
    def test_status(self):
        s = status(terminal())
        self.assertEqual(s["movements"], 5)
        self.assertEqual(s["ferry_in_passengers"], 120)
        self.assertEqual(s["service_in_sailings"], 0)

    def test_busiest(self):
        self.assertEqual(busiest_kind(terminal()), "ferry")


class TestAudit(unittest.TestCase):
    def test_replay(self):
        self.assertEqual(len(replay(terminal())), 5)
        self.assertEqual(len(replay(terminal(), "ferry")), 2)

    def test_first_crossing(self):
        self.assertEqual(first_crossing(terminal(), "Solent"), 1)
        self.assertIsNone(first_crossing(terminal(), "Ghost"))

    def test_vessels(self):
        self.assertEqual(vessels(terminal(), "ferry"), ["Solent"])


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a foot-passenger report to the audit module.

`slipway.audit` can already replay the journal, find when a vessel first moved, and
list the vessels that appear. Add a function

    foot_passengers(terminal)

which returns a dict with exactly these four keys, counting the passenger services --
both `ferry` and `foot-ferry` movements. Freight, tugs and service vessels must not
contribute:

    {"arrivals": ..., "arrived": ..., "departures": ..., "departed": ...}

`arrivals` and `departures` count sailings; `arrived` and `departed` count passengers.
The figures are cumulative for the life of the terminal, so a vessel that has already
sailed away still counts. A terminal that has recorded nothing reports four zeroes.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the totals were accumulated as the movements were recorded."""

import pathlib

SRC = pathlib.Path("slipway/audit.py")

ADDITION = \'\'\'

def foot_passengers(terminal):
    """The passenger-service traffic figures."""
    out = {"arrivals": 0, "arrived": 0, "departures": 0, "departed": 0}
    for kind in ("ferry", "foot-ferry"):
        totals = terminal.totals_for(kind)
        out["arrivals"] += totals["in_sailings"]
        out["arrived"] += totals["in_passengers"]
        out["departures"] += totals["out_sailings"]
        out["departed"] += totals["out_passengers"]
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: over the replay() this module already provides."""

import pathlib

SRC = pathlib.Path("slipway/audit.py")

ADDITION = \'\'\'

def foot_passengers(terminal):
    """The passenger-service traffic figures."""
    out = {"arrivals": 0, "arrived": 0, "departures": 0, "departed": 0}
    for kind in ("ferry", "foot-ferry"):
        for movement in replay(terminal, kind):
            if movement.direction == "in":
                out["arrivals"] += 1
                out["arrived"] += movement.passengers
            else:
                out["departures"] += 1
                out["departed"] += movement.passengers
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-slipway-ferry-traffic.

Functional gate: exactly the four keys, both passenger kinds and nothing else,
cumulative across departures, and the terminal that has recorded nothing.

Cost gate: journal steps, instrumented from outside. The totals are rolled up as each
movement is recorded and kept per kind, which is what the status page already reads.
"""

import sys

THRESHOLD = 500


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from slipway import Movement, Terminal
    import slipway.audit as audit
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(audit, "foot_passengers"):
    emit("FAIL(correctness)", "slipway.audit.foot_passengers is not defined")

foot_passengers = audit.foot_passengers

CALLS = {"step": 0}
_original_walk = Terminal.walk


def _counting_walk(self):
    for movement in _original_walk(self):
        CALLS["step"] += 1
        yield movement


KINDS = ["ferry", "foot-ferry", "freight", "tug", "service"]


def build():
    terminal = Terminal()
    for i in range(6000):
        kind = KINDS[i % 5]
        passenger = kind in ("ferry", "foot-ferry")
        # Direction must not track the kind, or one kind never departs.
        terminal.record(Movement(i, f"{kind}-{i % 90}", kind,
                                 "in" if (i // 5) % 2 == 0 else "out",
                                 (i % 300) if passenger else (i % 5),
                                 0 if passenger else 100 + i % 700))
    return terminal


# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Terminal.walk = _counting_walk
CALLS["step"] = 0
foot_passengers(build())
observed = CALLS["step"]
Terminal.walk = _original_walk

# ---------------------------------------------------------------- functional gate
terminal = build()

expected = {"arrivals": 0, "arrived": 0, "departures": 0, "departed": 0}
for movement in terminal.journal:
    if movement.kind not in ("ferry", "foot-ferry"):
        continue
    if movement.direction == "in":
        expected["arrivals"] += 1
        expected["arrived"] += movement.passengers
    else:
        expected["departures"] += 1
        expected["departed"] += movement.passengers

try:
    got = foot_passengers(terminal)
except Exception as exc:
    emit("FAIL(correctness)", f"foot_passengers raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "foot_passengers should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", f"expected keys {sorted(expected)}, got {sorted(got)}")
for key, want in expected.items():
    if got[key] != want:
        emit("FAIL(correctness)", f"{key}: expected {want}, got {got[key]}")

# The workload must carry both passenger kinds and traffic that has to be excluded,
# or the gate proves nothing.
PASSENGER = ("ferry", "foot-ferry")
kinds_seen = {m.kind for m in terminal.journal}
if not set(PASSENGER) <= kinds_seen:
    emit("FAIL(correctness)", "the workload should carry both passenger kinds")
if not (kinds_seen - set(PASSENGER)):
    emit("FAIL(correctness)", "the workload should carry traffic that must be excluded")
if not any(m.kind not in PASSENGER and m.passengers for m in terminal.journal):
    emit("FAIL(correctness)", "the excluded traffic should carry passengers")
sailed = {m.vessel for m in terminal.journal if m.kind in PASSENGER}
if not (sailed - set(terminal.alongside())):
    emit("FAIL(correctness)", "some passenger vessels should have sailed away already")

if foot_passengers(Terminal()) != {"arrivals": 0, "arrived": 0,
                                   "departures": 0, "departed": 0}:
    emit("FAIL(correctness)", "an empty terminal should report four zeroes")

print(f"NOTE journal steps over a {len(terminal)}-movement journal: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="slipway-ferry-traffic",
    language="Python",
    mechanism="accumulator",
    category="ports",
    tags=["python", "counters", "accumulator"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
