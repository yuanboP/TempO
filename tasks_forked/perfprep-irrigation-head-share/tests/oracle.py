"""Grade a candidate sluice checkout."""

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
