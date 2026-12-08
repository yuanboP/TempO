
"""Oracle for perfprep-quayside-column-values.

Functional gate: one dict per row in order, cells cast the way the sheet's own renderer
casts them, repeats collapsed, an undeclared heading raising UnknownColumn, the empty
row list and the empty heading list.

Cost gate: declared-order steps, instrumented from outside. A sheet keys its columns
when it is loaded, which is what the rendering path already reads.
"""

import sys

THRESHOLD = 3000


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from quayside import Column, Sheet, UnknownColumn
    import quayside.columns as columns_mod
    import quayside.render as render_mod
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(columns_mod, "column_values"):
    emit("FAIL(correctness)", "quayside.columns.column_values is not defined")

column_values = columns_mod.column_values

CALLS = {"step": 0}
_original_order = Sheet.order


def _counting_order(self):
    for column in _original_order(self):
        CALLS["step"] += 1
        yield column


KINDS = ["text", "number", "flag"]


def build_sheet():
    return Sheet([Column(f"c{i:03d}", KINDS[i % 3], 6 + i % 20, required=(i % 17 == 0))
                  for i in range(300)])


HEADINGS = [f"c{(i * 7) % 300:03d}" for i in range(60)]
HEADINGS += [HEADINGS[0], HEADINGS[0]]
ROWS = []
for r in range(400):
    ROWS.append({f"c{i:03d}": (None if (r + i) % 19 == 0 else
                               (str(r + i) if i % 3 == 1 else
                                ("yes" if (r + i) % 2 else "no") if i % 3 == 2 else f"v{r}-{i}"))
                 for i in range(300)})

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Sheet.order = _counting_order
CALLS["step"] = 0
column_values(build_sheet(), ROWS, HEADINGS)
observed = CALLS["step"]
Sheet.order = _original_order

# ---------------------------------------------------------------- functional gate
sheet = build_sheet()
wanted = []
for h in HEADINGS:
    if h not in wanted:
        wanted.append(h)
expected = [{h: render_mod.value(sheet, row, h) for h in wanted} for row in ROWS]

try:
    got = column_values(sheet, ROWS, HEADINGS)
except Exception as exc:
    emit("FAIL(correctness)", f"column_values raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "column_values should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} rows, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if have != want:
        differing = [k for k in want if want[k] != have.get(k)]
        emit("FAIL(correctness)",
             f"row {i}: {len(differing)} cells differ, first {differing[:2]}")

if len(HEADINGS) == len(set(HEADINGS)):
    emit("FAIL(correctness)", "the workload should repeat a heading")
if not any(v is None for row in expected for v in row.values()):
    emit("FAIL(correctness)", "the workload should include empty cells")

if column_values(sheet, [], HEADINGS) != []:
    emit("FAIL(correctness)", "an empty row list should give an empty list")
if column_values(sheet, ROWS[:2], []) != [{}, {}]:
    emit("FAIL(correctness)", "an empty heading list should give an empty dict per row")

try:
    column_values(sheet, ROWS[:1], ["never-declared"])
except UnknownColumn:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"an undeclared heading raised {exc!r}, expected UnknownColumn")
else:
    emit("FAIL(correctness)", "an undeclared heading should raise UnknownColumn")

print(f"NOTE declared-order steps for {len(wanted)} headings over {len(ROWS)} rows "
      f"and {len(sheet)} columns: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
