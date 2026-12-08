
import sys

sys.path.insert(0, ".")

import stagewatch
import stagewatch.wire as wire
from stagewatch import Archive, GaugeLink, MemoryBackend
from stagewatch.recession import baseflow_index, is_receding, recession_constant

GAUGES = [
    "ashby", "brill", "corve", "dunmow", "elham", "fenny", "girton",
    "hallow", "ilsley", "jevington", "kelsale", "lyneham", "marden", "nately",
]
WINDOW = (0, 90)


def rows_for(index):
    peak = 30.0 + 6.0 * index
    return [
        (0, peak * 0.55),
        (15, peak),
        (30, peak * 0.86),
        (45, peak * 0.74),
        (60, peak * 0.66),
        (75, peak * 0.61),
        (90, peak * 0.58),
        (105, peak * 0.40),
    ]


BACKEND_ROWS = {gauge: rows_for(i) for i, gauge in enumerate(GAUGES)}


def fresh_archive():
    backend = MemoryBackend(BACKEND_ROWS)
    link = GaugeLink(backend)
    return backend, link, Archive(link)


def expected_report(backend, gauge_ids, window):
    report = {}
    for gauge_id in gauge_ids:
        if gauge_id in report:
            continue
        values = [stage for _, stage in backend.rows(gauge_id, window)]
        report[gauge_id] = {
            "constant": recession_constant(values),
            "baseflow_index": baseflow_index(values),
            "receding": is_receding(values),
            "span": len(values),
        }
    return report


def fail(reason, detail):
    print("detail: %s" % detail)
    print("FAIL(%s)" % reason)
    sys.exit(1)


report_fn = getattr(stagewatch.recession, "recession_report", None)
if report_fn is None:
    fail("correctness", "stagewatch.recession.recession_report is missing")
if getattr(stagewatch, "recession_report", None) is None:
    fail("correctness", "recession_report is not exported from the stagewatch package")

# ---- functional gate -------------------------------------------------------
checks = [
    (GAUGES, WINDOW),
    (["corve", "ashby", "corve", "elham", "ashby"], WINDOW),
    (["brill"], (15, 60)),
    (["dunmow", "girton"], (500, 900)),
    ([], WINDOW),
]
for gauge_ids, window in checks:
    backend, _, archive = fresh_archive()
    try:
        got = report_fn(archive, list(gauge_ids), window)
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "raised %r for %r %r" % (exc, gauge_ids, window))
    want = expected_report(backend, gauge_ids, window)
    if not isinstance(got, dict):
        fail("correctness", "expected a dict, got %r" % type(got))
    if list(got) != list(want):
        fail("correctness", "key order %r != %r" % (list(got), list(want)))
    if got != want:
        fail("correctness", "values %r != %r" % (got, want))

backend, _, archive = fresh_archive()
try:
    report_fn(archive, ["ashby", "not-a-gauge"], WINDOW)
except KeyError:
    pass
except Exception as exc:  # noqa: BLE001
    fail("correctness", "unknown gauge raised %r, expected KeyError" % exc)
else:
    fail("correctness", "unknown gauge did not raise KeyError")

# ---- instrumented workload -------------------------------------------------
original_exchange = wire.GaugeLink.exchange
counter = {"n": 0}


def counting_exchange(self, frames):
    counter["n"] += 1
    return original_exchange(self, frames)


wire.GaugeLink.exchange = counting_exchange
try:
    _, _, archive = fresh_archive()
    counter["n"] = 0
    result = report_fn(archive, list(GAUGES), WINDOW)
finally:
    wire.GaugeLink.exchange = original_exchange

if len(result) != len(GAUGES):
    fail("correctness", "instrumented run returned %d entries" % len(result))

observed = counter["n"]
threshold = 3
print("gauges in workload: %d" % len(GAUGES))
print("link traversals observed: %d" % observed)
print("threshold: <= %d" % threshold)
if observed <= threshold:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
