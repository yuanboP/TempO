import sys

sys.path.insert(0, ".")

THRESHOLD = 6

from warproom import profiles
from warproom.pieces import Piece
from warproom import reports
from warproom.planning import PlanningError, plan_piece


def build(count):
    out = []
    for n in range(count):
        if n % 2 == 0:
            out.append(
                Piece(
                    piece_id="W-%03d" % n,
                    loom_model="delacroix-8",
                    threading=(1, 2, 3, 4),
                    treadling=(1, 3, 2, 4),
                    width_dents=260 + n,
                    ends_per_dent=2,
                    picks=1200 + 10 * n,
                )
            )
        else:
            out.append(
                Piece(
                    piece_id="W-%03d" % n,
                    loom_model="hollander-12",
                    threading=(1, 2, 5, 9, 11),
                    treadling=(1, 4, 7, 12),
                    width_dents=380 + n,
                    ends_per_dent=2,
                    picks=2000 + 10 * n,
                )
            )
    return out


def expected_rows(pieces):
    rows = []
    for piece in pieces:
        plan = plan_piece(piece)
        rows.append(
            {
                "piece": plan.piece_id,
                "model": plan.model,
                "shafts": list(plan.shafts),
                "lift_groups": list(plan.lift_groups),
                "warp_ends": plan.warp_ends,
                "reed_dents": plan.reed_dents,
                "sheds": plan.sheds,
                "picks": plan.picks,
            }
        )
    return rows


def fail_correctness(why):
    print("reason: %s" % why)
    print("FAIL(correctness)")
    sys.exit(0)


shed_report = getattr(reports, "shed_report", None)
if shed_report is None:
    fail_correctness("warproom.reports.shed_report is missing")

# ---- functional gate -----------------------------------------------------
gate = build(5)
try:
    got = shed_report(gate)
except Exception as exc:
    fail_correctness("shed_report raised %r" % (exc,))

if not isinstance(got, list):
    fail_correctness("shed_report returned %s, expected list" % type(got).__name__)
want = expected_rows(gate)
if len(got) != len(want):
    fail_correctness("got %d rows, expected %d" % (len(got), len(want)))
for i, (g, w) in enumerate(zip(got, want)):
    if not isinstance(g, dict):
        fail_correctness("row %d is %s, expected dict" % (i, type(g).__name__))
    if set(g) != set(w):
        fail_correctness("row %d keys %r, expected %r" % (i, sorted(g), sorted(w)))
    if g != w:
        fail_correctness("row %d is %r, expected %r" % (i, g, w))

try:
    empty = shed_report([])
except Exception as exc:
    fail_correctness("shed_report([]) raised %r" % (exc,))
if empty != []:
    fail_correctness("shed_report([]) returned %r" % (empty,))

bad = [
    Piece("W-bad", "vosges-4", (1, 7), (1, 2), 100, 2, 10),
]
try:
    shed_report(bad)
except PlanningError:
    pass
except Exception as exc:
    fail_correctness("undressable piece raised %r, expected PlanningError" % (exc,))
else:
    fail_correctness("undressable piece did not raise PlanningError")

order = shed_report(list(reversed(gate)))
if [r["piece"] for r in order] != [p.piece_id for p in reversed(gate)]:
    fail_correctness("rows are not in the order the pieces were given")

# ---- measurement ---------------------------------------------------------
workload = build(20)

calls = []
original = profiles.load_profile


def counting(model):
    calls.append(model)
    return original(model)


profiles.load_profile = counting
try:
    shed_report(workload)
finally:
    profiles.load_profile = original

observed = len(calls)
print("shed book reads on first use: %d (threshold %d)" % (observed, THRESHOLD))
print("distinct loom models in workload: %d" % len({p.loom_model for p in workload}))
if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
