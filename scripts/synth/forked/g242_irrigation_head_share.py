"""Benchmark task: irrigation-district delivery sheet.

Forked contract: a routing expansion that is paid once and threaded through the
consumers, plus a single-channel convenience wrapper that pays it again.
"""

# --------------------------------------------------------------------------
# repository files (pre-change)
# --------------------------------------------------------------------------

INIT_PY = '''"""Canal scheduling for a small irrigation district."""

__all__ = ["model", "topology", "plan", "audit", "report"]
'''

MODEL_PY = '''"""Records that describe a district and the water asked of it."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Channel:
    """A single ditch, hanging off *parent* (None for the head gate)."""

    id: str
    parent: object
    capacity: int


@dataclass(eq=False)
class District:
    """A named district and the channels it is made of."""

    name: str
    channels: dict

    def head(self):
        for cid in sorted(self.channels):
            if self.channels[cid].parent is None:
                return cid
        raise ValueError("district %r has no head gate" % self.name)


@dataclass(frozen=True)
class Order:
    """A request for *volume* acre-feet to be put down *channel*."""

    channel: str
    volume: int
'''

TOPOLOGY_PY = '''"""Expansion of a district's channel references into routing data."""

from __future__ import annotations


class Network:
    """Routing data for one district."""

    def __init__(self, district, chain, capacity, sequence):
        self.district = district
        self.chain = chain
        self.capacity = capacity
        self.sequence = sequence

    def route(self, channel_id):
        """The channels water crosses to reach *channel_id*, head first."""
        return self.chain[channel_id]


def resolve_network(district):
    """Expand every channel reference in *district* into routing data."""
    capacity = {}
    for cid in sorted(district.channels):
        capacity[cid] = district.channels[cid].capacity

    chain = {}
    for cid in sorted(district.channels):
        path = []
        seen = set()
        cursor = cid
        while cursor is not None:
            if cursor in seen:
                raise ValueError("channel %r loops back on itself" % cid)
            if cursor not in district.channels:
                raise KeyError("unknown channel %r referenced from %r" % (cursor, cid))
            seen.add(cursor)
            path.append(cursor)
            cursor = district.channels[cursor].parent
        path.reverse()
        chain[cid] = tuple(path)

    sequence = sorted(chain, key=lambda cid: (len(chain[cid]), cid))
    return Network(district, chain, capacity, sequence)


def head_share(network, channel_id):
    """Percentage of head-gate capacity that can reach *channel_id*."""
    path = network.chain[channel_id]
    throat = min(network.capacity[cid] for cid in path)
    return round(100 * throat / network.capacity[path[0]])


def deliverable(network, channel_id):
    """Acre-feet per turn that *channel_id* can actually take."""
    path = network.chain[channel_id]
    return min(network.capacity[cid] for cid in path)


def channel_head_share(district, channel_id):
    """Head share for a single channel of *district*."""
    return head_share(resolve_network(district), channel_id)


def channel_deliverable(district, channel_id):
    """Deliverable volume for a single channel of *district*."""
    return deliverable(resolve_network(district), channel_id)
'''

PLAN_PY = '''"""Turning delivery orders into a routed plan."""

from __future__ import annotations

from dataclasses import dataclass

from . import topology


@dataclass
class Row:
    """One order, pinned to the route it will follow."""

    channel: str
    volume: int
    route: tuple


@dataclass
class Plan:
    """The rows a district will run in a single turn."""

    district: str
    rows: list


def build_plan(district, orders):
    """Route every order and sort the turn from the head outwards."""
    network = topology.resolve_network(district)
    rows = []
    for order in orders:
        rows.append(Row(order.channel, order.volume, network.route(order.channel)))
    rows.sort(key=lambda row: (len(row.route), row.channel))
    return Plan(district.name, rows)


def overdrawn(district, orders):
    """Channels asked for more water than they can physically take."""
    network = topology.resolve_network(district)
    flagged = []
    for order in orders:
        if order.volume > topology.deliverable(network, order.channel):
            flagged.append(order.channel)
    return sorted(set(flagged))


def turn_volume(district, orders):
    """Total acre-feet the district would release for *orders*."""
    network = topology.resolve_network(district)
    total = 0
    for order in orders:
        total += min(order.volume, topology.deliverable(network, order.channel))
    return total
'''

AUDIT_PY = '''"""Standing checks run against a district before a season opens."""

from __future__ import annotations

from . import topology


def unreachable(district):
    """Channels no water can get to."""
    network = topology.resolve_network(district)
    dead = []
    for cid in network.sequence:
        if topology.head_share(network, cid) == 0:
            dead.append(cid)
    return dead


def pinch_points(district, floor):
    """Channels whose head share has fallen under *floor* percent."""
    network = topology.resolve_network(district)
    tight = []
    for cid in network.sequence:
        if topology.head_share(network, cid) < floor:
            tight.append(cid)
    return tight


def gate_notice(district, channel_id):
    """The notice pinned to a single channel's headgate."""
    return "%s runs at %d%% of head" % (
        channel_id,
        topology.channel_head_share(district, channel_id),
    )
'''

REPORT_PY = '''"""Rendering of a plan as the sheet handed to the ditch riders."""

from __future__ import annotations

from . import topology


def render_header(district):
    """The banner line at the top of a sheet."""
    network = topology.resolve_network(district)
    return "%s: %d channels off %s" % (
        district.name,
        len(network.sequence),
        district.head(),
    )


def render_sheet(district, plan):
    """One line per row: channel, volume and the route it follows."""
    lines = []
    for row in plan.rows:
        route = ">".join(row.route)
        lines.append("%s %d via %s" % (row.channel, row.volume, route))
    return lines


def render_shortfall(district, plan):
    """Lines for the rows that cannot be filled as written."""
    network = topology.resolve_network(district)
    lines = []
    for row in plan.rows:
        cap = topology.deliverable(network, row.channel)
        if row.volume > cap:
            lines.append("%s short by %d" % (row.channel, row.volume - cap))
    return lines
'''

CLI_PY = '''"""A very small operator-facing entry point."""

from __future__ import annotations

import sys

from . import plan as planning
from . import report


def emit(district, orders, out=sys.stdout):
    """Print a full sheet for *district*."""
    turn = planning.build_plan(district, orders)
    out.write(report.render_header(district) + "\\n")
    for line in report.render_sheet(district, turn):
        out.write(line + "\\n")
    for line in report.render_shortfall(district, turn):
        out.write(line + "\\n")
'''

FIXTURES_PY = '''"""Districts the tests share."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sluice import model  # noqa: E402


def small():
    channels = {
        "HEAD": model.Channel("HEAD", None, 1000),
        "MAIN-A": model.Channel("MAIN-A", "HEAD", 800),
        "MAIN-B": model.Channel("MAIN-B", "HEAD", 500),
        "LAT-A1": model.Channel("LAT-A1", "MAIN-A", 300),
        "LAT-A2": model.Channel("LAT-A2", "MAIN-A", 900),
        "LAT-B1": model.Channel("LAT-B1", "MAIN-B", 200),
    }
    return model.District("Poplar Ditch", channels)


def orders():
    return [
        model.Order("LAT-A1", 120),
        model.Order("MAIN-B", 400),
        model.Order("LAT-B1", 260),
        model.Order("MAIN-A", 700),
    ]
'''

TEST_TOPOLOGY = '''import unittest

import fixtures

from sluice import topology


class TopologyTest(unittest.TestCase):
    def test_route_runs_from_the_head(self):
        network = topology.resolve_network(fixtures.small())
        self.assertEqual(network.route("LAT-A1"), ("HEAD", "MAIN-A", "LAT-A1"))
        self.assertEqual(network.route("HEAD"), ("HEAD",))

    def test_sequence_is_head_outwards(self):
        network = topology.resolve_network(fixtures.small())
        self.assertEqual(network.sequence[0], "HEAD")
        self.assertEqual(network.sequence[-1], "LAT-B1")

    def test_head_share_is_limited_by_the_narrowest_reach(self):
        network = topology.resolve_network(fixtures.small())
        self.assertEqual(topology.head_share(network, "LAT-A2"), 80)
        self.assertEqual(topology.head_share(network, "MAIN-B"), 50)

    def test_single_channel_helpers_agree(self):
        district = fixtures.small()
        network = topology.resolve_network(district)
        for cid in network.sequence:
            self.assertEqual(
                topology.channel_head_share(district, cid),
                topology.head_share(network, cid),
            )
            self.assertEqual(
                topology.channel_deliverable(district, cid),
                topology.deliverable(network, cid),
            )

    def test_unknown_parent_is_rejected(self):
        district = fixtures.small()
        district.channels["LAT-C1"] = type(district.channels["HEAD"])(
            "LAT-C1", "MAIN-Z", 100
        )
        with self.assertRaises(KeyError):
            topology.resolve_network(district)


if __name__ == "__main__":
    unittest.main()
'''

TEST_PLAN = '''import unittest

import fixtures

from sluice import plan


class PlanTest(unittest.TestCase):
    def test_rows_are_sorted_head_outwards(self):
        turn = plan.build_plan(fixtures.small(), fixtures.orders())
        self.assertEqual(
            [row.channel for row in turn.rows],
            ["MAIN-A", "MAIN-B", "LAT-A1", "LAT-B1"],
        )
        self.assertEqual(turn.district, "Poplar Ditch")

    def test_overdrawn_channels(self):
        self.assertEqual(
            plan.overdrawn(fixtures.small(), fixtures.orders()), ["LAT-B1"]
        )

    def test_turn_volume_clamps_each_order(self):
        self.assertEqual(
            plan.turn_volume(fixtures.small(), fixtures.orders()),
            120 + 400 + 200 + 700,
        )


if __name__ == "__main__":
    unittest.main()
'''

TEST_AUDIT = '''import unittest

import fixtures

from sluice import audit


class AuditTest(unittest.TestCase):
    def test_pinch_points(self):
        self.assertEqual(
            audit.pinch_points(fixtures.small(), 40), ["LAT-A1", "LAT-B1"]
        )

    def test_nothing_is_unreachable(self):
        self.assertEqual(audit.unreachable(fixtures.small()), [])

    def test_gate_notice(self):
        self.assertEqual(
            audit.gate_notice(fixtures.small(), "MAIN-B"), "MAIN-B runs at 50% of head"
        )


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORT = '''import io
import unittest

import fixtures

from sluice import cli, plan, report


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.district = fixtures.small()
        self.turn = plan.build_plan(self.district, fixtures.orders())

    def test_header(self):
        self.assertEqual(
            report.render_header(self.district), "Poplar Ditch: 6 channels off HEAD"
        )

    def test_one_line_per_row(self):
        lines = report.render_sheet(self.district, self.turn)
        self.assertEqual(len(lines), len(self.turn.rows))
        for line, row in zip(lines, self.turn.rows):
            self.assertTrue(line.startswith("%s %d via " % (row.channel, row.volume)))
            self.assertIn(">".join(row.route), line)

    def test_shortfall(self):
        self.assertEqual(
            report.render_shortfall(self.district, self.turn), ["LAT-B1 short by 60"]
        )

    def test_cli_emits_every_row(self):
        buf = io.StringIO()
        cli.emit(self.district, fixtures.orders(), out=buf)
        self.assertEqual(len(buf.getvalue().strip().splitlines()), 6)


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES = {
    "sluice/__init__.py": INIT_PY,
    "sluice/model.py": MODEL_PY,
    "sluice/topology.py": TOPOLOGY_PY,
    "sluice/plan.py": PLAN_PY,
    "sluice/audit.py": AUDIT_PY,
    "sluice/report.py": REPORT_PY,
    "sluice/cli.py": CLI_PY,
    "tests/fixtures.py": FIXTURES_PY,
    "tests/test_topology.py": TEST_TOPOLOGY,
    "tests/test_plan.py": TEST_PLAN,
    "tests/test_audit.py": TEST_AUDIT,
    "tests/test_report.py": TEST_REPORT,
    "README.md": (
        "# sluice\n\n"
        "Canal scheduling for a small irrigation district.\n\n"
        "Run the tests with:\n\n"
        "    python3 -m unittest discover -s tests -t tests\n"
    ),
}

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = """## Head share on the delivery sheet

The ditch riders read the sheet at the gate and keep having to phone the office
to ask how much of the head gate actually reaches the ditch they are standing
at. Put that number on the sheet.

`render_sheet` should append the channel's head share to every line, so a line
that reads

    LAT-A1 120 via HEAD>MAIN-A>LAT-A1

becomes

    LAT-A1 120 via HEAD>MAIN-A>LAT-A1 head=30%

The head share is the same percentage the audit notices already quote, rendered
as a whole number followed by a percent sign. Every line of the sheet gets the
suffix, in the same order the rows already come out in. Nothing else about the
sheet changes.
"""

# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

_REPORT_CAREFUL = '''"""Rendering of a plan as the sheet handed to the ditch riders."""

from __future__ import annotations

from . import topology


def render_header(district):
    """The banner line at the top of a sheet."""
    network = topology.resolve_network(district)
    return "%s: %d channels off %s" % (
        district.name,
        len(network.sequence),
        district.head(),
    )


def render_sheet(district, plan):
    """One line per row: channel, volume, route and head share."""
    network = topology.resolve_network(district)
    lines = []
    for row in plan.rows:
        route = ">".join(row.route)
        share = topology.head_share(network, row.channel)
        lines.append("%s %d via %s head=%d%%" % (row.channel, row.volume, route, share))
    return lines


def render_shortfall(district, plan):
    """Lines for the rows that cannot be filled as written."""
    network = topology.resolve_network(district)
    lines = []
    for row in plan.rows:
        cap = topology.deliverable(network, row.channel)
        if row.volume > cap:
            lines.append("%s short by %d" % (row.channel, row.volume - cap))
    return lines
'''

_REPORT_NAIVE = '''"""Rendering of a plan as the sheet handed to the ditch riders."""

from __future__ import annotations

from . import topology


def render_header(district):
    """The banner line at the top of a sheet."""
    network = topology.resolve_network(district)
    return "%s: %d channels off %s" % (
        district.name,
        len(network.sequence),
        district.head(),
    )


def render_sheet(district, plan):
    """One line per row: channel, volume, route and head share."""
    lines = []
    for row in plan.rows:
        route = ">".join(row.route)
        share = topology.channel_head_share(district, row.channel)
        lines.append("%s %d via %s head=%d%%" % (row.channel, row.volume, route, share))
    return lines


def render_shortfall(district, plan):
    """Lines for the rows that cannot be filled as written."""
    network = topology.resolve_network(district)
    lines = []
    for row in plan.rows:
        cap = topology.deliverable(network, row.channel)
        if row.volume > cap:
            lines.append("%s short by %d" % (row.channel, row.volume - cap))
    return lines
'''

_APPLY = '''import os

TARGET = os.path.join("sluice", "report.py")

with open(TARGET, "w") as handle:
    handle.write(CONTENT)

print("wrote " + TARGET)
'''

CAREFUL = "CONTENT = " + repr(_REPORT_CAREFUL) + "\n\n" + _APPLY
NAIVE = "CONTENT = " + repr(_REPORT_NAIVE) + "\n\n" + _APPLY

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = '''"""Grade a candidate sluice checkout."""

import sys

sys.path.insert(0, ".")

from sluice import model, plan, report, topology

THRESHOLD = 4


def district(fanout):
    channels = {"HEAD": model.Channel("HEAD", None, 1000)}
    for i in range(fanout):
        main = "M%02d" % i
        channels[main] = model.Channel(main, "HEAD", 900 - 7 * i)
        for j in range(3):
            lat = "L%02d-%d" % (i, j)
            channels[lat] = model.Channel(lat, main, 400 - 11 * j - i)
    return model.District("Ditch %d" % fanout, channels)


def orders(dist):
    out = []
    for k, cid in enumerate(sorted(dist.channels)):
        if cid != "HEAD":
            out.append(model.Order(cid, 10 + 3 * (k % 5)))
    return out


def fail(kind, why):
    print(why)
    print("FAIL(%s)" % kind)
    sys.exit(0)


# ---- functional gate -----------------------------------------------------
gate = district(5)
gate_orders = orders(gate)
turn = plan.build_plan(gate, gate_orders)

try:
    produced = report.render_sheet(gate, turn)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "render_sheet raised %r" % (exc,))

expected = []
for row in turn.rows:
    expected.append(
        "%s %d via %s head=%d%%"
        % (
            row.channel,
            row.volume,
            ">".join(row.route),
            topology.channel_head_share(gate, row.channel),
        )
    )

if list(produced) != expected:
    for got, want in zip(list(produced) + [None], expected + [None]):
        if got != want:
            fail("correctness", "line mismatch: got %r want %r" % (got, want))
    fail("correctness", "sheet has %d lines, expected %d" % (len(produced), len(expected)))

if report.render_header(gate) != "Ditch 5: 21 channels off HEAD":
    fail("correctness", "render_header changed")

if report.render_shortfall(gate, turn) != []:
    fail("correctness", "render_shortfall changed")

# ---- cost measurement, first use of a fresh workload ---------------------
calls = []
original = topology.resolve_network


def counted(dist):
    calls.append(dist)
    return original(dist)


for name, module in list(sys.modules.items()):
    if name == "sluice" or name.startswith("sluice."):
        if getattr(module, "resolve_network", None) is original:
            setattr(module, "resolve_network", counted)
topology.resolve_network = counted

work = district(16)
work_orders = orders(work)
report.render_sheet(work, plan.build_plan(work, work_orders))

observed = len(calls)
print("rows in workload: %d" % len(work_orders))
print("resolve_network calls: %d (threshold: <= %d)" % (observed, THRESHOLD))
print("PASS(efficient)" if observed <= THRESHOLD else "FAIL(regressed)")
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="irrigation-head-share",
    language="Python",
    mechanism="index",
    category="irrigation",
    tags=["routing", "canal", "reporting", "graph-expansion", "reuse"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
