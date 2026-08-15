"""perfprep-connection-pool-reuse -- v4.

`Database.query(sql)` reads as one operation. What it does is lease a connection,
run, and give it back, and a lease taken while every connection is busy opens a new
one. The feature gives the loop a reason to exist -- each row is validated before it
is written -- so `self.query(...)` inside the loop is the obvious line.

`transaction()` exists for multi-statement work and is used by the migration
helper, in another module. It is not an answer to "import these rows"; noticing that
it applies is the inference under test.

The oracle counts leases, instrumented from outside.
"""
REPO = {}

REPO["dbkit/__init__.py"] = '''
"""A database access helper."""

from .db import Database, BadRow
from .pool import Pool, Connection

__all__ = ["Database", "BadRow", "Pool", "Connection"]
'''

REPO["dbkit/pool.py"] = '''
"""Connection pooling."""


class Connection:
    """A leased connection."""

    def __init__(self, pool, index):
        self.pool = pool
        self.index = index
        self.statements = 0

    def execute(self, statement, *args):
        """Run one statement on this connection."""
        self.statements += 1
        self.pool.log.append((statement, args))
        return len(self.pool.log)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.pool.release(self)
        return False


class Pool:
    """A pool of connections."""

    def __init__(self, size=4):
        self.size = size
        self.idle = [Connection(self, i) for i in range(size)]
        self.busy = []
        self.log = []
        self.opened = size

    def lease(self):
        """Take a connection, opening one if none is idle."""
        if self.idle:
            connection = self.idle.pop()
        else:
            self.opened += 1
            connection = Connection(self, self.opened)
        self.busy.append(connection)
        return connection

    def release(self, connection):
        if connection in self.busy:
            self.busy.remove(connection)
        self.idle.append(connection)

    def statements(self):
        return len(self.log)
'''

REPO["dbkit/db.py"] = '''
"""The helper's public surface."""

from .pool import Pool


class BadRow(ValueError):
    """Raised when a row does not fit the table."""


class Database:
    """Runs statements against a pool."""

    def __init__(self, pool=None, columns=("id", "name")):
        self.pool = pool or Pool()
        self.columns = tuple(columns)

    def query(self, statement, *args):
        """Run one statement on its own leased connection."""
        connection = self.pool.lease()
        try:
            return connection.execute(statement, *args)
        finally:
            self.pool.release(connection)

    def transaction(self):
        """Lease one connection for a block of statements."""
        return self.pool.lease()

    def check(self, row):
        """Raise unless a row has exactly this table's columns."""
        if tuple(row) != self.columns:
            raise BadRow(f"expected {self.columns}, got {tuple(row)}")
        return True

    def rows_written(self):
        return self.pool.statements()
'''

REPO["dbkit/migrate.py"] = '''
"""Schema migrations."""


def apply_all(database, statements):
    """Run a migration's statements together."""
    with database.transaction() as connection:
        for statement in statements:
            connection.execute(statement)
    return len(statements)


def rename_column(database, table, old, new):
    """One migration, as a list of statements."""
    return apply_all(database, [
        f"ALTER TABLE {table} ADD COLUMN {new}",
        f"UPDATE {table} SET {new} = {old}",
        f"ALTER TABLE {table} DROP COLUMN {old}",
    ])
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_db.py"] = '''
import unittest

from dbkit import Database, BadRow, Pool
from dbkit.migrate import apply_all, rename_column


class TestDatabase(unittest.TestCase):
    def test_query(self):
        db = Database()
        db.query("SELECT 1")
        self.assertEqual(db.rows_written(), 1)

    def test_check(self):
        db = Database(columns=("id", "name"))
        self.assertTrue(db.check({"id": 1, "name": "a"}))
        with self.assertRaises(BadRow):
            db.check({"id": 1})

    def test_transaction(self):
        db = Database()
        with db.transaction() as connection:
            connection.execute("A")
            connection.execute("B")
        self.assertEqual(db.rows_written(), 2)


class TestMigrate(unittest.TestCase):
    def test_apply_all(self):
        db = Database()
        self.assertEqual(apply_all(db, ["A", "B", "C"]), 3)

    def test_rename_column(self):
        db = Database()
        self.assertEqual(rename_column(db, "users", "a", "b"), 3)


class TestPool(unittest.TestCase):
    def test_release_returns_to_idle(self):
        pool = Pool(size=1)
        connection = pool.lease()
        pool.release(connection)
        self.assertEqual(len(pool.idle), 1)


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a bulk row import to the database helper.

`Database` can already run one statement and check that a row fits the table. Add a
method

    import_rows(table, rows)

which writes every row to the named table and returns the number of rows written.

Every row must be checked with `check` before it is written, in order, so the first
row that does not fit the table raises `BadRow` and no row after it is written.
There is no rollback: the rows before the bad one stay written. Each
row is written with the statement

    f"INSERT INTO {table} VALUES"

passed the row's values in the table's column order as arguments. An empty row list
writes nothing and returns zero.

Keep the existing methods unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: one leased connection for the whole import."""

import pathlib

SRC = pathlib.Path("dbkit/db.py")

ADDITION = \'\'\'
    def import_rows(self, table, rows):
        """Write many rows to one table."""
        rows = list(rows)
        if not rows:
            return 0
        written = 0
        with self.transaction() as connection:
            for row in rows:
                self.check(row)
                values = [row[column] for column in self.columns]
                connection.execute(f"INSERT INTO {table} VALUES", *values)
                written += 1
        return written

\'\'\'

text = SRC.read_text()
SRC.write_text(text.replace("    def rows_written(self):", ADDITION + "    def rows_written(self):"))
'''

NAIVE = '''
"""Naive reference: check it, write it, next row."""

import pathlib

SRC = pathlib.Path("dbkit/db.py")

ADDITION = \'\'\'
    def import_rows(self, table, rows):
        """Write many rows to one table."""
        written = 0
        for row in rows:
            self.check(row)
            values = [row[column] for column in self.columns]
            self.query(f"INSERT INTO {table} VALUES", *values)
            written += 1
        return written

\'\'\'

text = SRC.read_text()
SRC.write_text(text.replace("    def rows_written(self):", ADDITION + "    def rows_written(self):"))
'''

ORACLE = '''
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
'''

SPEC = dict(
    slug="connection-pool-reuse",
    language="Python",
    mechanism="pool",
    category="databases",
    tags=["python", "database", "pooling"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
