"""Grade a bed_report implementation.

Functional gate first, then count calibration handshakes on the first use of
the workload. Instrumentation wraps glasshouse.link.negotiate from outside the
package; the implementation is never asked to call anything invented here.
"""

import os
import sys
import traceback

sys.path.insert(0, os.getcwd())

WORKLOAD_BED = "north-range"
THRESHOLD = 6


def fail(kind, detail):
    print("detail: %s" % detail)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    try:
        import glasshouse.link as link_mod
        from glasshouse.controller import Controller
        from glasshouse.estate import build_registry
        from glasshouse.link import connect
        from glasshouse.manifolds import UnknownBed
        from glasshouse.readings import ZoneReading
    except Exception:
        fail("correctness", "package did not import: %s" % traceback.format_exc())

    registry = build_registry()

    # ---- expected values, derived without the controller -------------------
    def expected_for(bed_id):
        rows = []
        for zone in sorted(registry.zones_in(bed_id), key=lambda z: z.zone_id):
            if zone.state == "dormant":
                continue
            link = connect(registry.manifold(zone.manifold))
            rows.append(
                (zone.zone_id, zone.tap, link.sample(zone.tap), link.position(zone.tap))
            )
            link.close()
        return rows

    # ---- functional gate ---------------------------------------------------
    controller = Controller(build_registry())
    if not hasattr(controller, "bed_report"):
        fail("correctness", "Controller has no bed_report")

    for bed_id in ("north-range", "south-house", "cold-frame"):
        try:
            got = controller.bed_report(bed_id)
        except Exception:
            fail("correctness", "bed_report(%r) raised: %s" % (bed_id, traceback.format_exc()))
        if not isinstance(got, list):
            fail("correctness", "bed_report(%r) returned %r, not a list" % (bed_id, type(got)))
        want = expected_for(bed_id)
        if len(got) != len(want):
            fail("correctness", "bed_report(%r): %d rows, expected %d" % (bed_id, len(got), len(want)))
        for row, ref in zip(got, want):
            if not isinstance(row, ZoneReading):
                fail("correctness", "bed_report(%r) yielded %r, not a ZoneReading" % (bed_id, row))
            if tuple(row) != ref:
                fail("correctness", "bed_report(%r): got %r expected %r" % (bed_id, tuple(row), ref))

    try:
        controller.bed_report("no-such-bed")
    except UnknownBed:
        pass
    except Exception:
        fail("correctness", "unknown bed raised the wrong error: %s" % traceback.format_exc())
    else:
        fail("correctness", "unknown bed did not raise UnknownBed")

    # positions must survive the report untouched
    before = [tuple(r) for r in controller.bed_report(WORKLOAD_BED)]
    after = [tuple(r) for r in controller.bed_report(WORKLOAD_BED)]
    if before != after:
        fail("correctness", "the report is not read only")
    controller.shutdown()

    # ---- measurement -------------------------------------------------------
    calls = []
    real_negotiate = link_mod.negotiate

    def counting_negotiate(manifold):
        calls.append(manifold.manifold_id)
        return real_negotiate(manifold)

    link_mod.negotiate = counting_negotiate
    try:
        fresh = Controller(build_registry())
        fresh.bed_report(WORKLOAD_BED)
    except Exception:
        link_mod.negotiate = real_negotiate
        fail("correctness", "instrumented run raised: %s" % traceback.format_exc())
    finally:
        link_mod.negotiate = real_negotiate

    observed = len(calls)
    print("handshakes on first bed_report(%r): %d" % (WORKLOAD_BED, observed))
    print("threshold: <= %d" % THRESHOLD)
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
