"""Grader for the plan_rotation feature. Run with python3 from the repo root."""

import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 8
WORKLOAD = 300


def fail(kind, message):
    print(message)
    print("FAIL({})".format(kind))
    raise SystemExit(1)


try:
    import apiary
    import apiary.matching as matching
    import apiary.rotation as rotation
    from apiary.models import Frame, Hive, RotationRequest
except Exception as exc:  # noqa: BLE001
    fail("correctness", "import failed: {!r}".format(exc))

plan_rotation = getattr(rotation, "plan_rotation", None)
if not callable(plan_rotation):
    fail("correctness", "apiary.rotation.plan_rotation is missing")


# ---------------------------------------------------------------- functional gate
def gate():
    hive = Hive("OUT-3", [
        Frame("BX-0001", 0, comb_age=1),
        Frame("BX-0002", 1, comb_age=4),
        Frame("BX-0003", 2, comb_age=0),
    ])
    requests = [
        RotationRequest("BX-0003", 0, "retire"),
        RotationRequest("bx 0002", 1, "hold"),
        RotationRequest("BX-4242", 3, "swap"),
        RotationRequest("BX-0001", 0, "shuffle"),
    ]
    plan = plan_rotation(hive, requests)
    orders = list(plan.orders)
    assert len(orders) == 4, "expected 4 orders, got {}".format(len(orders))
    assert [o.status for o in orders] == ["move", "settled", "missing", "contested"], \
        "statuses were {}".format([o.status for o in orders])
    assert [o.tag for o in orders] == ["BX-0003", "bx 0002", "BX-4242", "BX-0001"], \
        "tags were {}".format([o.tag for o in orders])
    assert [o.target_position for o in orders] == [0, 1, 3, 0]
    assert [o.from_position for o in orders] == [2, 1, None, 0], \
        "from_position were {}".format([o.from_position for o in orders])
    assert [o.comb_age for o in orders] == [0, 4, None, 1], \
        "comb_age were {}".format([o.comb_age for o in orders])
    assert [o.reason for o in orders] == ["retire", "hold", "swap", "shuffle"]
    assert plan.moved == 1, "moved was {}".format(plan.moved)
    assert plan.untouched == 1, "untouched was {}".format(plan.untouched)

    # a missing tag must not claim its target position
    hive2 = Hive("OUT-4", [Frame("BX-0005", 0, comb_age=2)])
    plan2 = plan_rotation(hive2, [
        RotationRequest("BX-4242", 0, "a"),
        RotationRequest("BX-0005", 0, "b"),
    ])
    assert [o.status for o in plan2.orders] == ["missing", "settled"], \
        "missing tag claimed a slot: {}".format([o.status for o in plan2.orders])
    assert plan2.moved == 0 and plan2.untouched == 1

    # a contested order must not claim the slot either, and bare serials resolve
    hive3 = Hive("OUT-5", [Frame("BX-0009", 0, comb_age=1),
                           Frame("BX-0010", 1, comb_age=2),
                           Frame("BX-0011", 2, comb_age=3)])
    plan3 = plan_rotation(hive3, [
        RotationRequest("9", 2, "x"),
        RotationRequest("BX-0010", 2, "y"),
        RotationRequest("BX/0011", 2, "z"),
    ])
    assert [o.status for o in plan3.orders] == ["move", "contested", "contested"], \
        "statuses were {}".format([o.status for o in plan3.orders])
    assert plan3.orders[0].from_position == 0, "bare serial did not resolve"
    assert plan3.moved == 1 and plan3.untouched == 0

    # empty request sequence
    plan4 = plan_rotation(hive3, [])
    assert list(plan4.orders) == [] and plan4.moved == 0 and plan4.untouched == 0


try:
    gate()
except AssertionError as exc:
    fail("correctness", "behaviour check failed: {}".format(exc))
except Exception as exc:  # noqa: BLE001
    fail("correctness", "behaviour check raised: {!r}".format(exc))


# ----------------------------------------------------- instrumentation (external)
original = matching.frame_lookup
counter = {"calls": 0}


def counted(hive):
    counter["calls"] += 1
    return original(hive)


for module_name, module in list(sys.modules.items()):
    if module_name != "apiary" and not module_name.startswith("apiary."):
        continue
    if module is None:
        continue
    for attribute, value in list(vars(module).items()):
        if value is original:
            setattr(module, attribute, counted)


# ------------------------------------------------------------------- measured run
frames = [Frame("BX-%04d" % i, i, comb_age=i % 7) for i in range(WORKLOAD)]
big_hive = Hive("OUT-BIG", frames)
big_requests = [RotationRequest("BX-%04d" % i, (i + 5) % WORKLOAD, "cycle")
                for i in range(WORKLOAD)]

counter["calls"] = 0
try:
    result = plan_rotation(big_hive, big_requests)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "workload run raised: {!r}".format(exc))

if len(list(result.orders)) != WORKLOAD:
    fail("correctness", "workload produced {} orders, expected {}".format(
        len(list(result.orders)), WORKLOAD))

observed = counter["calls"]
print("frame tables built on the first batch: {}".format(observed))
print("threshold: {}".format(THRESHOLD))
print("workload: {} requests against {} mounted frames".format(WORKLOAD, WORKLOAD))

if observed <= THRESHOLD:
    print("PASS(efficient)")
    raise SystemExit(0)

print("FAIL(regressed)")
raise SystemExit(1)
