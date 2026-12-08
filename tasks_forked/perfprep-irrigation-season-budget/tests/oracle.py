"""Grades an implementation of dripline.reports.season_budget."""

import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 4

GATE_TEXT = """
zone north-lawn
  every mon,wed,fri at 06:00 for 25m
  every sat at 19:30 for 40m soak 4
zone hedge-row
  every tue,thu at 05:45 for 15m
zone orchard
  every mon at 06:10 for 30m
zone raised-beds
  every mon,tue,wed,thu,fri,sat,sun at 05:00 for 7m soak 3
"""


def bench_text(zone_count):
    lines = []
    for index in range(zone_count):
        lines.append("zone bed-%02d" % index)
        lines.append(
            "  every mon,wed,fri at %02d:%02d for %dm soak 3"
            % (4 + index % 6, (index * 7) % 60, 12 + index % 9)
        )
        lines.append(
            "  every sun at %02d:%02d for %dm" % (18 + index % 4, (index * 11) % 60, 20)
        )
    return "\n".join(lines) + "\n"


BENCH_ZONES = 48


def fail(kind, message):
    print("observed=n/a threshold<=%d" % THRESHOLD)
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    try:
        from dripline import hardware, plans, reports
        from dripline.parser import parse_schedule
        from dripline.source import ScheduleSource
    except Exception as exc:  # pragma: no cover - import failure is a hard fail
        fail("correctness", "import failed: %r" % exc)

    season_budget = getattr(reports, "season_budget", None)
    if season_budget is None:
        fail("correctness", "dripline.reports.season_budget is missing")

    # ---- functional gate -------------------------------------------------
    def expected(text, zone_ids, weeks):
        plan = parse_schedule(text)
        out = {}
        for zone_id in zone_ids:
            zone = plan.zones.get(zone_id)
            minutes = zone.total_minutes() if zone is not None else 0
            out[zone_id] = round(minutes * hardware.flow_lpm(zone_id) * weeks, 2)
        return out

    gate_source = ScheduleSource("gate", GATE_TEXT, revision=7)
    cases = [
        (["north-lawn", "hedge-row"], 1),
        (["orchard", "raised-beds", "north-lawn"], 4),
        (["hedge-row"], 13),
        (["roof-planter", "north-lawn"], 2),
        ([], 3),
    ]
    for zone_ids, weeks in cases:
        try:
            got = season_budget(gate_source, zone_ids, weeks)
        except Exception as exc:
            fail("correctness", "season_budget(%r, %r) raised %r" % (zone_ids, weeks, exc))
        want = expected(GATE_TEXT, zone_ids, weeks)
        if not isinstance(got, dict):
            fail("correctness", "expected a dict, got %r" % type(got).__name__)
        if sorted(got) != sorted(want):
            fail("correctness", "keys %r, expected %r" % (sorted(got), sorted(want)))
        for zone_id in want:
            if abs(float(got[zone_id]) - want[zone_id]) > 1e-6:
                fail(
                    "correctness",
                    "%s over %d weeks: got %r, expected %r"
                    % (zone_id, weeks, got[zone_id], want[zone_id]),
                )

    try:
        default_weeks = season_budget(gate_source, ["north-lawn"])
    except TypeError as exc:
        fail("correctness", "weeks must default to 1: %r" % exc)
    if abs(float(default_weeks["north-lawn"]) - expected(GATE_TEXT, ["north-lawn"], 1)["north-lawn"]) > 1e-6:
        fail("correctness", "weeks did not default to 1")

    # ---- cost gate -------------------------------------------------------
    import dripline.parser as parser_module
    import dripline.plans as plans_module

    calls = [0]
    original = parse_schedule

    def counting(text):
        calls[0] += 1
        return original(text)

    parser_module.parse_schedule = counting
    plans_module.parse_schedule = counting

    bench = ScheduleSource("bench", bench_text(BENCH_ZONES), revision=1)
    bench_zone_ids = ["bed-%02d" % index for index in range(BENCH_ZONES)]
    plans.clear_plans()
    calls[0] = 0
    try:
        result = season_budget(bench, bench_zone_ids, 6)
    except Exception as exc:
        parser_module.parse_schedule = original
        plans_module.parse_schedule = original
        fail("correctness", "bench workload raised %r" % exc)
    parser_module.parse_schedule = original
    plans_module.parse_schedule = original

    want = expected(bench.text, bench_zone_ids, 6)
    for zone_id in want:
        if abs(float(result[zone_id]) - want[zone_id]) > 1e-6:
            fail("correctness", "bench %s: got %r, expected %r" % (zone_id, result[zone_id], want[zone_id]))

    observed = calls[0]
    print("observed=%d threshold<=%d (zones=%d)" % (observed, THRESHOLD, BENCH_ZONES))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
