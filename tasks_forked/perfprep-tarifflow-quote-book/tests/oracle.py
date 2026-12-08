
"""Oracle for perfprep-tarifflow-quote-book.

Functional gate: one figure per order in order, agreeing with the package's own
single-order quote, unpriced bands reported as None, the run picking up a tariff that
moved before it started, and the empty run.

Cost gate: source reads, instrumented from outside. The source can say cheaply which
revision it is on and the table reloads only when that has moved, which is what the
quoting path already relies on.
"""

import sys

THRESHOLD = 6


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from tarifflow import Source, Table
    import tarifflow.desk as desk
    import tarifflow.quoting as quoting
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(desk, "quote_run"):
    emit("FAIL(correctness)", "tarifflow.desk.quote_run is not defined")

quote_run = desk.quote_run

CALLS = {"read": 0}
_original_read = Source.read


def _counting_read(self):
    CALLS["read"] += 1
    return _original_read(self)


BANDS = [f"band{i}" for i in range(120)]
LINES = [f"{b}={round(0.5 + i * 0.05, 3)}" for i, b in enumerate(BANDS)]

ORDERS = []
for i in range(900):
    band = BANDS[i % len(BANDS)] if i % 9 else f"unpriced{i % 4}"
    ORDERS.append({"band": band, "weight": 1 + (i % 40)})


def build():
    source = Source(LINES)
    table = Table(source)
    return source, table


# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Source.read = _counting_read
_, cost_table = build()
CALLS["read"] = 0
quote_run(cost_table, ORDERS)
observed = CALLS["read"]
Source.read = _original_read

# ---------------------------------------------------------------- functional gate
source, table = build()
expected = quoting.book(table, ORDERS)

try:
    got = quote_run(table, ORDERS)
except Exception as exc:
    emit("FAIL(correctness)", f"quote_run raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "quote_run should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} figures, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"order {i}: expected {want!r}, got {have!r}")

if None not in expected:
    emit("FAIL(correctness)", "the workload should include unpriced bands")

# A run must pick up a tariff that moved while the table was not looking.
source2, table2 = build()
source2.publish([f"{b}=9.0" for b in BANDS])
after = quote_run(table2, ORDERS[:5])
want_after = [None if o["band"].startswith("unpriced") else round(9.0 * o["weight"], 2)
              for o in ORDERS[:5]]
if after != want_after:
    emit("FAIL(correctness)",
         f"a run should see a tariff published before it: expected {want_after}, got {after}")

if quote_run(table, []) != []:
    emit("FAIL(correctness)", "an empty run should give an empty list")

print(f"NOTE source reads for a {len(ORDERS)}-order run: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
