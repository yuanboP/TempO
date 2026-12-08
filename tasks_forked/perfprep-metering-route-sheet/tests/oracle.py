"""Grading rig for the route sheet feature."""

import subprocess
import sys

ROUTE = "R-07"
SILENT = {"M-0018", "M-0031"}
THRESHOLD = 4


def fail(kind, note=""):
    if note:
        print(note)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


def main():
    suite = subprocess.run([sys.executable, "-m", "unittest", "discover", "-q"],
                           capture_output=True, text=True)
    if suite.returncode != 0:
        fail("correctness", "existing test suite failed:\n" + suite.stdout + suite.stderr)

    try:
        from tapline import loopback, registry, routes, transport
    except Exception as exc:
        fail("correctness", "import failed: %r" % (exc,))

    sheet_fn = getattr(routes, "route_sheet", None)
    if not callable(sheet_fn):
        fail("correctness", "tapline.routes.route_sheet is missing")

    values = loopback.synthetic_values()

    tally = {"polls": 0}
    original_poll = transport.Concentrator.poll

    def counting_poll(self, frames):
        tally["polls"] += 1
        return original_poll(self, frames)

    transport.Concentrator.poll = counting_poll
    try:
        link = loopback.loopback_link(values, silent=SILENT)
        observed_sheet = sheet_fn(link, ROUTE)
        polls = tally["polls"]

        # further checks below are not part of the measurement
        second = sheet_fn(loopback.loopback_link(values, silent=set()), "R-02")
        empty_link = loopback.loopback_link({}, silent=set())
        third = sheet_fn(empty_link, "R-01")
    except Exception as exc:
        transport.Concentrator.poll = original_poll
        fail("correctness", "route_sheet raised %r" % (exc,))
    finally:
        transport.Concentrator.poll = original_poll

    def expected(route_id, silent, present):
        rows = []
        for position, meter in enumerate(routes.stops_for(route_id), 1):
            if meter.retired:
                reading, status = None, "retired"
            elif meter.id in silent or meter.id not in present:
                reading, status = None, "missed"
            else:
                reading = present[meter.id]
                status = "check" if reading > meter.ceiling else "ok"
            rows.append({"stop": position, "meter": meter.id,
                         "address": meter.address, "reading": reading,
                         "status": status})
        return rows

    cases = [(observed_sheet, expected(ROUTE, SILENT, values), ROUTE),
             (second, expected("R-02", set(), values), "R-02"),
             (third, expected("R-01", set(), {}), "R-01 (dead link)")]

    for got, want, label in cases:
        if not isinstance(got, list):
            fail("correctness", "%s: route_sheet returned %s, expected a list"
                 % (label, type(got).__name__))
        if len(got) != len(want):
            fail("correctness", "%s: %d rows, expected %d" % (label, len(got), len(want)))
        for got_row, want_row in zip(got, want):
            if not isinstance(got_row, dict):
                fail("correctness", "%s: row is %s, expected a dict"
                     % (label, type(got_row).__name__))
            for key, value in want_row.items():
                if got_row.get(key, "<missing>") != value:
                    fail("correctness", "%s stop %s: %s was %r, expected %r"
                         % (label, want_row["stop"], key,
                            got_row.get(key, "<missing>"), value))

    stops = len(routes.stops_for(ROUTE))
    print("route %s: %d stops" % (ROUTE, stops))
    print("concentrator polls on first sheet: %d" % polls)
    print("threshold: %d" % THRESHOLD)

    if polls > THRESHOLD:
        print("FAIL(regressed)")
        raise SystemExit(1)
    print("PASS(efficient)")


if __name__ == "__main__":
    main()
