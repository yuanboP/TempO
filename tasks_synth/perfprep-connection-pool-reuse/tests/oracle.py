
"""Oracle for perfprep-connection-pool-reuse.

Functional gate: rows written, order, statement text and arguments, the empty list,
and the bad row that stops the import.

Cost gate: leases taken, instrumented from outside.
"""

import sys

THRESHOLD = 20


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from dbkit import Database, BadRow, Pool
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(Database, "import_rows"):
    emit("FAIL(correctness)", "Database.import_rows is not defined")

CALLS = {"lease": 0}
_original_lease = Pool.lease


def _counting_lease(self):
    CALLS["lease"] += 1
    return _original_lease(self)


COLUMNS = ("id", "name")
ROWS = [{"id": i, "name": f"row-{i}"} for i in range(300)]

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
db2 = Database(columns=COLUMNS)
Pool.lease = _counting_lease
CALLS["lease"] = 0
db2.import_rows("people", ROWS)
observed = CALLS["lease"]
Pool.lease = _original_lease

# ---------------------------------------------------------------- functional gate
db = Database(columns=COLUMNS)
try:
    written = db.import_rows("people", ROWS)
except Exception as exc:
    emit("FAIL(correctness)", f"import_rows raised {exc!r}")

if written != len(ROWS):
    emit("FAIL(correctness)", f"expected {len(ROWS)} rows written, got {written}")

log = db.pool.log
if len(log) != len(ROWS):
    emit("FAIL(correctness)", f"expected {len(ROWS)} statements, got {len(log)}")
for i, (statement, args) in enumerate(log):
    if statement != "INSERT INTO people VALUES":
        emit("FAIL(correctness)", f"statement {i}: got {statement!r}")
    if list(args) != [ROWS[i]["id"], ROWS[i]["name"]]:
        emit("FAIL(correctness)", f"row {i}: expected {ROWS[i]!r}, got {args!r}")

if Database(columns=COLUMNS).import_rows("people", []) != 0:
    emit("FAIL(correctness)", "an empty row list should write nothing")

partial = Database(columns=COLUMNS)
mixed = [{"id": 1, "name": "a"}, {"id": 2, "name": "b"}, {"id": 3}, {"id": 4, "name": "d"}]
try:
    partial.import_rows("people", mixed)
except BadRow:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"a bad row raised {exc!r}, expected BadRow")
else:
    emit("FAIL(correctness)", "a row that does not fit the table should raise BadRow")
if partial.rows_written() != 2:
    emit("FAIL(correctness)",
         f"rows before the bad one should be written, got {partial.rows_written()}")

print(f"NOTE leases taken for importing {len(ROWS)} rows: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
