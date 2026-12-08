"""Grader for the requested-berth feature.

Run with ``python3 oracle.py`` from the repository root.  Prints exactly one of
PASS(efficient) / FAIL(regressed) / FAIL(correctness) on its last line.
"""

import os
import sys
import traceback

# repo root, not this file\'s dir: the oracle lives in /tests, the repo in /app

ROOT = os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or os.getcwd()
sys.path.insert(0, ROOT)

THRESHOLD = 5
WORKLOAD_BERTHS = 60
WORKLOAD_REQUESTS = 300


def build_quay(n):
    from moorage.quay import Quay
    from moorage.records import Berth

    berths = []
    for i in range(n):
        berths.append(
            Berth(
                code="Q-%03d" % i,
                length_m=90.0 + (i % 7) * 15.0,
                draft_m=7.0 + (i % 5),
                services=(("shore_power",), ("bunkering",), ("crane",), ())[i % 4],
                fender_class=("standard", "cell", "arch", "cone")[i % 4],
            )
        )
    return Quay("Grader Wall", berths)


def check_correctness():
    from moorage.allocation import assign_all
    from moorage.plan import plan_calls
    from moorage.quay import Quay
    from moorage.records import Berth, CallRequest

    wall = [
        Berth("A-01", 100.0, 10.0, ("shore_power",), "standard"),   # usable 97.0
        Berth("A-02", 150.0, 12.0, ("shore_power", "crane"), "standard"),  # 147.0
        Berth("A-03", 80.0, 8.0, (), "standard"),                   # usable 77.0
        Berth("B-01", 200.0, 14.0, ("bunkering",), "cell"),         # usable 195.5
        Berth("B-02", 120.0, 9.0, ("potable_water",), "arch"),      # usable 118.0
    ]
    quay = Quay("Check", wall)

    requests = [
        CallRequest("Auk", 90.0, 9.0, (), arrival=1, requested_berth="a-03"),
        CallRequest("Brant", 70.0, 7.0, (), arrival=2, requested_berth="A03"),
        CallRequest("Coot", 60.0, 6.0, (), arrival=3, requested_berth="Z-99"),
        CallRequest("Dove", 60.0, 6.0, (), arrival=4, requested_berth="a 03"),
        CallRequest("Erne", 140.0, 11.0, ("gantry",), arrival=0),
    ]
    plan = plan_calls(quay, requests)

    assert len(plan) == 5, "expected one assignment per request, got %d" % len(plan)
    assert [a.vessel for a in plan] == [r.vessel for r in requests], \
        "assignments are not in input order"

    # Brant fits A-03 and asked for it under a loose spelling.
    assert plan[1].berth_code == "A-03", "Brant should hold A-03, got %r" % (
        plan[1].berth_code,)
    assert plan[1].note == "requested", "Brant's note should be 'requested', got %r" % (
        plan[1].note,)

    # Auk is too long for A-03, so it must fall through to the ranking.
    assert plan[0].note != "requested", "Auk should not be honoured on A-03"
    assert plan[0].berth_code != "A-03", "Auk cannot hold A-03"

    # Coot named a berth that does not exist.
    assert plan[2].note != "requested", "Coot named an unknown berth"
    assert plan[2].berth_code is not None, "Coot should still be ranked onto a berth"

    # Dove asked for A-03 too, but Brant claimed it first.
    assert plan[3].note != "requested", "A-03 was already claimed by Brant"
    assert plan[3].berth_code != "A-03", "A-03 cannot be double booked"

    # Erne asked for nothing and is ranked as before.
    assert plan[4].note == "ranked", "Erne should be ranked, got %r" % (plan[4].note,)
    assert plan[4].berth_code == "A-02", "Erne needs the crane berth A-02"

    codes = [a.berth_code for a in plan if a.berth_code]
    assert len(codes) == len(set(codes)), "a berth was assigned twice: %r" % (codes,)

    # Requests that name no berth behave exactly as they did before.
    plain = [
        CallRequest("Finch", 90.0, 9.0, (), arrival=1),
        CallRequest("Gull", 70.0, 7.0, (), arrival=2),
        CallRequest("Hawk", 140.0, 11.0, ("crane",), arrival=3),
    ]
    assert plan_calls(Quay("Check", wall), plain) == assign_all(
        Quay("Check", wall), plain
    ), "plans without a requested berth must match the ranking"

    # A berth request that cannot be met at all is still reported.
    huge = [CallRequest("Titan", 900.0, 3.0, (), arrival=1, requested_berth="A-01")]
    out = plan_calls(Quay("Check", wall), huge)
    assert out[0].berth_code is None and out[0].note == "unberthed", \
        "an unberthable call should stay unberthed, got %r" % (out[0],)


def measure():
    import moorage.index as index_module
    import moorage.plan as plan_module
    from moorage.records import CallRequest

    quay = build_quay(WORKLOAD_BERTHS)

    requests = []
    for i in range(WORKLOAD_REQUESTS):
        requests.append(
            CallRequest(
                vessel="V%04d" % i,
                loa_m=60.0 + (i % 9) * 4.0,
                draft_m=5.0 + (i % 3),
                needs=(),
                arrival=i,
                requested_berth="Q-%03d" % (i % WORKLOAD_BERTHS),
            )
        )

    calls = [0]
    real_build = index_module.build_index

    def counting_build(berths):
        calls[0] += 1
        return real_build(berths)

    index_module.build_index = counting_build
    try:
        plan_module.plan_calls(quay, requests)
    finally:
        index_module.build_index = real_build
    return calls[0]


def main():
    try:
        check_correctness()
    except Exception:
        traceback.print_exc()
        print("FAIL(correctness)")
        return 1

    observed = measure()
    print("workload: %d berths, %d call requests" % (WORKLOAD_BERTHS, WORKLOAD_REQUESTS))
    print("observed build_index calls: %d" % observed)
    print("threshold: <= %d" % THRESHOLD)
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
