import os
import sys

sys.path.insert(0, os.getcwd())

from pressroom import library, marks, records as records_mod, registry as registry_mod
from pressroom import run as run_mod
from pressroom import stylesheet

THRESHOLD = 12
STOCKS = ("book", "cover", "insert")


def fail(kind, message):
    print("oracle: %s" % message)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


def make_records(count):
    seed = 20240917
    out = []
    for index in range(count):
        seed = (seed * 1103515245 + 12345) % (1 << 31)
        line_count = 24 + (seed >> 7) % 44
        lines = []
        for _ in range(line_count):
            seed = (seed * 1103515245 + 12345) % (1 << 31)
            lines.append("m" * (8 + (seed >> 5) % 96))
        out.append(records_mod.Record("R%04d" % index, lines, STOCKS[index % len(STOCKS)]))
    return out


def expected(registry, sheet_id, record_list):
    sheets = {}
    for stock in sorted({record.stock for record in record_list}):
        sheets[stock] = registry.sheet(sheet_id, stock)
    out = []
    for record in record_list:
        sheet = sheets[record.stock]
        used = sheet.measure("body", record.lines)
        capacity = sheet.capacity("body")
        if used > capacity:
            out.append(
                {"record": record.record_id, "stock": record.stock, "over": used - capacity}
            )
    out.sort(key=lambda mark: mark["record"])
    return out


def open_case(sheet_id, record_list, stock="book"):
    registry = registry_mod.SheetRegistry(library.sources())
    return registry, run_mod.open_run(sheet_id, record_list, stock=stock, registry=registry)


WORKLOAD = make_records(320)

if not hasattr(marks, "overflow_marks"):
    fail("correctness", "pressroom.marks.overflow_marks is missing")

# ---------------------------------------------------------------- correctness
cases = [
    ("trade", WORKLOAD, "book"),
    ("pocket", WORKLOAD[:60], "insert"),
    ("trade", make_records(40), "cover"),
    ("trade", [records_mod.Record("R000", ["short"], "book")], "book"),
    ("trade", [], "book"),
]

for sheet_id, record_list, stock in cases:
    registry, run = open_case(sheet_id, record_list, stock)
    try:
        observed = marks.overflow_marks(run)
    except Exception as error:
        fail("correctness", "overflow_marks raised %r on sheet %r" % (error, sheet_id))
    want = expected(registry, sheet_id, record_list)
    try:
        got = [dict(mark) for mark in observed]
    except Exception:
        fail("correctness", "overflow_marks did not return a list of dicts")
    if got != want:
        fail(
            "correctness",
            "sheet %r stock %r: expected %d marks, got %d (first mismatch near %r)"
            % (
                sheet_id,
                stock,
                len(want),
                len(got),
                next(
                    (w for w, g in zip(want, got) if w != g),
                    want[len(got):][:1] or got[len(want):][:1],
                ),
            ),
        )

probe = expected(registry_mod.SheetRegistry(library.sources()), "trade", WORKLOAD)
if len(probe) < 20:
    fail("correctness", "oracle fixture is degenerate: only %d overflow marks" % len(probe))

# ------------------------------------------------------------------ cost gate
registry, run = open_case("trade", WORKLOAD, "book")

calls = {"n": 0}
real_compile = stylesheet.compile_sheet


def counting_compile(*args, **kwargs):
    calls["n"] += 1
    return real_compile(*args, **kwargs)


stylesheet.compile_sheet = counting_compile
try:
    marks.overflow_marks(run)
finally:
    stylesheet.compile_sheet = real_compile

print("records in workload: %d" % len(run.records))
print("distinct stocks: %d" % len(sorted({r.stock for r in run.records})))
print("sheet compilations observed: %d" % calls["n"])
print("threshold: %d" % THRESHOLD)

if calls["n"] <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
