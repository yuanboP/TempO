"""Grader for the haulage rule-trace task."""

import sys

THRESHOLD = 8


def fail(kind, note=""):
    if note:
        print(note)
    print("FAIL(%s)" % kind)
    sys.exit(0 if kind == "regressed" else 1)


try:
    from haulage import selectors as sel
    from haulage.catalog import load_rules
    from haulage.rulebook import Rulebook
    from haulage.shipments import Shipment
except Exception as exc:  # pragma: no cover
    fail("correctness", "import failed: %r" % (exc,))

try:
    from haulage.rulebook import TraceEntry  # noqa: F401
except Exception as exc:
    fail("correctness", "TraceEntry is not importable from haulage.rulebook: %r" % (exc,))

FIELDS = ("code", "lane_match", "service_match", "weight_match", "applied")

CASES = [
    Shipment("R1", "US-CA", "US-NV", "ground", 10.0),
    Shipment("R2", "US-CA", "US-NV", "ground", 5000.0),
    Shipment("R3", "us_ny", " gb-lnd ", "air", 300.0),
    Shipment("R4", "ZZ-AAA", "ZZ-BBB", "ground", 1.0),
    Shipment("R5", "CN-SHA", "US-CA", "air", 26.0),
    Shipment("R6", "BR-SAO", "AR-BUE", "ground", 0.0),
]


def expected_for(rules, shipment):
    rows = []
    settled = False
    for rule in rules:
        lane = sel.selector_matches(rule.selector, shipment.origin, shipment.destination)
        service = rule.accepts_service(shipment.service)
        weight = float(shipment.weight_kg) >= float(rule.min_weight_kg)
        applied = bool(lane and service and weight and not settled)
        if applied:
            settled = True
        rows.append((rule.code, bool(lane), bool(service), bool(weight), applied))
    return rows


def observed_for(book, shipment):
    entries = book.trace(shipment)
    rows = []
    for entry in entries:
        for name in FIELDS:
            if not hasattr(entry, name):
                fail("correctness", "trace entry is missing field %r" % (name,))
        rows.append((
            entry.code,
            bool(entry.lane_match),
            bool(entry.service_match),
            bool(entry.weight_match),
            bool(entry.applied),
        ))
    return rows


rules = load_rules()

try:
    book = Rulebook(rules)
except Exception as exc:
    fail("correctness", "Rulebook(load_rules()) raised %r" % (exc,))

if not hasattr(book, "trace"):
    fail("correctness", "Rulebook has no trace()")

for shipment in CASES:
    try:
        got = observed_for(book, shipment)
    except Exception as exc:
        fail("correctness", "trace(%s) raised %r" % (shipment.reference, exc))
    want = expected_for(rules, shipment)
    if len(got) != len(want):
        fail("correctness", "trace(%s) returned %d entries, expected %d"
             % (shipment.reference, len(got), len(want)))
    if got != want:
        for index, (a, b) in enumerate(zip(got, want)):
            if a != b:
                fail("correctness", "trace(%s) entry %d is %r, expected %r"
                     % (shipment.reference, index, a, b))
        fail("correctness", "trace(%s) mismatch" % (shipment.reference,))
    quote = book.quote(shipment)
    hits = [row[0] for row in got if row[4]]
    if quote is None:
        if hits:
            fail("correctness", "trace(%s) applied %r but quote() returned None"
                 % (shipment.reference, hits))
    else:
        if hits != [quote.code]:
            fail("correctness", "trace(%s) applied %r but quote() chose %r"
                 % (shipment.reference, hits, quote.code))

if Rulebook([]).trace(Shipment("R0", "US-CA", "US-NV", "ground", 1.0)) != []:
    fail("correctness", "trace() on an empty rulebook must return []")

# Instrumentation: wrap the package function from the outside, after the
# rulebook has been built, and time a single first call to trace().
fresh = Rulebook(load_rules())
probe_shipment = Shipment("W1", "US-CA", "US-NV", "ground", 10.0)

original = sel.compile_selector
counter = {"n": 0}


def counted(pattern):
    counter["n"] += 1
    return original(pattern)


sel.compile_selector = counted
try:
    fresh.trace(probe_shipment)
finally:
    sel.compile_selector = original

observed = counter["n"]
print("selector compiles during the first trace(): %d (threshold %d, rules %d)"
      % (observed, THRESHOLD, len(fresh)))

if observed > THRESHOLD:
    fail("regressed")

print("PASS(efficient)")
