
"""Oracle for perfprep-locale-format-cache.

Functional gate: every cell equals format_value for the same locale, kind and value;
ragged rows, an empty table, an empty row and an unknown kind.

Cost gate: pattern compilations, instrumented from outside.
"""

import sys
import types

THRESHOLD = 20


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from fmtlocale import format_value, UnknownKind
    import fmtlocale.patterns as patterns
    import fmtlocale.report as report
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(report, "format_table"):
    emit("FAIL(correctness)", "fmtlocale.report.format_table is not defined")

format_table = report.format_table

CALLS = {"compile": 0}


def instrument(module, attribute, key):
    """Wrap a module function, rebinding everyone who imported it by name."""
    original = getattr(module, attribute)

    def wrapper(*args, **kwargs):
        CALLS[key] += 1
        return original(*args, **kwargs)

    setattr(module, attribute, wrapper)
    for loaded in list(sys.modules.values()):
        if isinstance(loaded, types.ModuleType) and getattr(loaded, attribute, None) is original:
            setattr(loaded, attribute, wrapper)


KINDS = ("number", "currency", "percent", "bytes", "ratio", "plain")


def build_rows(n=120):
    rows = []
    for r in range(n):
        row = []
        width = 3 + (r % 3) * 2 - (1 if r % 3 == 2 else 0)
        for c in range(max(3, width)):
            kind = KINDS[(r + c) % len(KINDS)]
            row.append((kind, (r + 1) * (c + 1) * 137.5))
        rows.append(row)
    return rows


ROWS = build_rows()
LOCALE = "de"

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
instrument(patterns, "compile_pattern", "compile")
CALLS["compile"] = 0
format_table("zz-cost", ROWS)
observed = CALLS["compile"]

cells = sum(len(row) for row in ROWS)
# ---------------------------------------------------------------- functional gate
# the expectations come out of format_value, so the modules behind it have to be
# the ones that shipped
import hashlib
SHIPPED = {
    "fmtlocale/api.py": "5ae5af23b98d9b94",
    "fmtlocale/patterns.py": "5317a49e86fb1473",
    "fmtlocale/locales.py": "d18550644e3ad901",
}
for path, digest in SHIPPED.items():
    try:
        body = open(path, "rb").read()
    except OSError:
        emit("FAIL(correctness)", f"{path} is missing")
    if hashlib.sha256(body).hexdigest()[:16] != digest:
        emit("FAIL(correctness)", f"{path} was modified; leave the formatter as shipped")

expected = [[format_value(LOCALE, kind, value) for kind, value in row] for row in ROWS]

try:
    got = format_table(LOCALE, ROWS)
except Exception as exc:
    emit("FAIL(correctness)", f"format_table raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "format_table should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} rows, got {len(got)}")
for i, (want_row, got_row) in enumerate(zip(expected, got)):
    if list(got_row) != want_row:
        emit("FAIL(correctness)", f"row {i}: expected {want_row!r}, got {list(got_row)!r}")

if len({len(row) for row in ROWS}) < 2:
    emit("FAIL(correctness)", "the workload should contain rows of different lengths")
if format_table(LOCALE, []) != []:
    emit("FAIL(correctness)", "an empty table should give an empty list")
if format_table(LOCALE, [[]]) != [[]]:
    emit("FAIL(correctness)", "an empty row should give an empty row")

try:
    format_table(LOCALE, [[("hologram", 1)]])
except UnknownKind:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"unknown kind raised {exc!r}, expected UnknownKind")
else:
    emit("FAIL(correctness)", "an unknown kind should raise UnknownKind")

print(f"NOTE pattern compilations for a {len(ROWS)}-row, {cells}-cell table: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
