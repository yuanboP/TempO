"""perfprep-index-stats-precompute -- the store computes each column's variety (its
distinct-value count) once at load time, kept on Table.profile solely so the explain
display can render it, while quarry/scan.py exposes distinct_count(store, table,
column), a correctly named singular helper that recounts by reading the whole column
through store.column. The request asks for a join-order chooser ranked by the number
of distinct values on each candidate's smaller side: grepping "distinct" lands
squarely on scan.distinct_count, and mapping it over both sides of every candidate is
the shortest, most obvious implementation -- it pays a full column scan 2N times. The
cheap implementation must have read store.load/Table.__init__ to notice that
profile.variety, maintained for the display, already holds the same number."""

REPO = {}

REPO["quarry/__init__.py"] = '''"""quarry: a small in-memory table store."""

from quarry.store import Table, TableStore

__all__ = ["Table", "TableStore"]
'''

REPO["quarry/store.py"] = '''"""In-memory table storage."""

from quarry.profile import build_profiles


class Table:
    """A named table with fixed columns."""

    def __init__(self, name, columns, rows):
        self.name = name
        self.columns = list(columns)
        self._data = []
        for row in rows:
            if len(row) != len(self.columns):
                raise ValueError("row width %d does not match %r" % (len(row), self.columns))
            self._data.append(tuple(row))
        self.profile = build_profiles(self.columns, self._data)


class TableStore:
    """Holds loaded tables by name."""

    def __init__(self):
        self._tables = {}

    def load(self, name, columns, rows):
        """Load a table, replacing any previous table with the same name."""
        table = Table(name, columns, rows)
        self._tables[name] = table
        return table

    def table(self, name):
        """Return the table called name."""
        if name not in self._tables:
            raise KeyError(name)
        return self._tables[name]

    def tables(self):
        """Return loaded table names in load order."""
        return list(self._tables)

    def rows(self, name):
        """Return a table's rows in load order."""
        return list(self.table(name)._data)

    def column(self, name, column):
        """Return one column's values in row order."""
        table = self.table(name)
        try:
            index = table.columns.index(column)
        except ValueError:
            raise KeyError(column)
        return [row[index] for row in table._data]
'''

REPO["quarry/profile.py"] = '''"""Per-column profiles for the explain display."""


class ColumnProfile:
    """Display facts for one column."""

    def __init__(self, name, kind, variety):
        self.name = name
        self.kind = kind
        self.variety = variety


def build_profiles(columns, rows):
    """Build a ColumnProfile for each column."""
    profiles = []
    for index, name in enumerate(columns):
        seen = set()
        for row in rows:
            seen.add(row[index])
        profiles.append(ColumnProfile(name, _kind(seen), len(seen)))
    return profiles


def _kind(values):
    """Classify a column by the values it holds."""
    kinds = {type(value).__name__ for value in values if value is not None}
    if not kinds:
        return "empty"
    if kinds <= {"int"}:
        return "int"
    if kinds <= {"int", "float"}:
        return "number"
    if kinds == {"str"}:
        return "text"
    return "mixed"
'''

REPO["quarry/explain.py"] = '''"""Plan and table display."""


def describe(store, name):
    """Render the column display for one table."""
    table = store.table(name)
    lines = ["%s (%d rows)" % (name, len(store.rows(name)))]
    for profile in table.profile:
        lines.append("  %-16s %-8s %d" % (profile.name, profile.kind, profile.variety))
    return "\\n".join(lines)


def catalog(store):
    """Render the display for every loaded table."""
    return "\\n\\n".join(describe(store, name) for name in store.tables())
'''

REPO["quarry/scan.py"] = '''"""Column scans."""


def distinct_count(store, table, column):
    """Count the distinct values in a column."""
    seen = set()
    for value in store.column(table, column):
        seen.add(value)
    return len(seen)


def value_range(store, table, column):
    """Return (min, max) over a column, or None when the table is empty."""
    values = store.column(table, column)
    if not values:
        return None
    return (min(values), max(values))


def frequency(store, table, column, value):
    """Count the rows where the column equals value."""
    return sum(1 for held in store.column(table, column) if held == value)
'''

REPO["quarry/check.py"] = '''"""Data checks."""

from quarry import scan


def verify_unique(store, table, column):
    """True when every value in the column appears exactly once."""
    return scan.distinct_count(store, table, column) == len(store.rows(table))


def verify_within(store, table, column, low, high):
    """True when every value in the column falls inside [low, high]."""
    bounds = scan.value_range(store, table, column)
    if bounds is None:
        return True
    return bounds[0] >= low and bounds[1] <= high
'''

REPO["quarry/planner.py"] = '''"""Join planning."""


def join_candidates(store, tables):
    """Enumerate joinable table pairs by shared column name."""
    candidates = []
    for position, left in enumerate(tables):
        left_columns = store.table(left).columns
        for right in tables[position + 1:]:
            right_columns = store.table(right).columns
            for column in left_columns:
                if column in right_columns:
                    candidates.append((left, column, right, column))
    return candidates
'''

REPO["quarry/ingest.py"] = '''"""CSV ingestion."""

import csv


def load_csv(store, name, path):
    """Load a CSV file with a header row into the store."""
    with open(path, newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        rows = [tuple(_convert(field) for field in row) for row in reader]
    return store.load(name, header, rows)


def _convert(text):
    """Turn a CSV field into an int, a float, or the original string."""
    for cast in (int, float):
        try:
            return cast(text)
        except ValueError:
            pass
    return text
'''

REPO["tests/test_store.py"] = '''import unittest

from quarry.store import TableStore


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.store = TableStore()
        self.store.load("pets", ["pet_id", "species"], [(1, "cat"), (2, "dog"), (3, "cat")])

    def test_rows(self):
        self.assertEqual(self.store.rows("pets"), [(1, "cat"), (2, "dog"), (3, "cat")])

    def test_column(self):
        self.assertEqual(self.store.column("pets", "species"), ["cat", "dog", "cat"])

    def test_unknown_table(self):
        with self.assertRaises(KeyError):
            self.store.rows("plants")

    def test_unknown_column(self):
        with self.assertRaises(KeyError):
            self.store.column("pets", "age")

    def test_ragged_row_rejected(self):
        with self.assertRaises(ValueError):
            self.store.load("bad", ["a", "b"], [(1,)])

    def test_reload_replaces(self):
        self.store.load("pets", ["pet_id"], [(9,)])
        self.assertEqual(self.store.rows("pets"), [(9,)])

    def test_tables_in_load_order(self):
        self.store.load("owners", ["owner_id"], [(1,)])
        self.assertEqual(self.store.tables(), ["pets", "owners"])


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_profile.py"] = '''import unittest

from quarry.profile import build_profiles
from quarry.store import TableStore


class ProfileTest(unittest.TestCase):
    def test_variety(self):
        store = TableStore()
        table = store.load("pets", ["pet_id", "species"],
                           [(1, "cat"), (2, "dog"), (3, "cat")])
        self.assertEqual([p.variety for p in table.profile], [3, 2])

    def test_kinds(self):
        profiles = build_profiles(["a", "b", "c", "d"],
                                  [(1, 1.5, "x", None), (2, 2, "y", None)])
        self.assertEqual([p.kind for p in profiles], ["int", "number", "text", "empty"])

    def test_mixed_kind(self):
        profiles = build_profiles(["a"], [(1,), ("one",)])
        self.assertEqual(profiles[0].kind, "mixed")


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_scan.py"] = '''import unittest

from quarry import scan
from quarry.store import TableStore


class ScanTest(unittest.TestCase):
    def setUp(self):
        self.store = TableStore()
        self.store.load("readings", ["sensor", "value"],
                        [("a", 3), ("b", 7), ("a", 3), ("c", 5)])

    def test_distinct_count(self):
        self.assertEqual(scan.distinct_count(self.store, "readings", "sensor"), 3)

    def test_value_range(self):
        self.assertEqual(scan.value_range(self.store, "readings", "value"), (3, 7))

    def test_value_range_empty(self):
        self.store.load("empty", ["x"], [])
        self.assertIsNone(scan.value_range(self.store, "empty", "x"))

    def test_frequency(self):
        self.assertEqual(scan.frequency(self.store, "readings", "sensor", "a"), 2)

    def test_unknown_column(self):
        with self.assertRaises(KeyError):
            scan.distinct_count(self.store, "readings", "ghost")


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_explain.py"] = '''import unittest

from quarry import explain
from quarry.store import TableStore


class ExplainTest(unittest.TestCase):
    def setUp(self):
        self.store = TableStore()
        self.store.load("pets", ["pet_id", "species"], [(1, "cat"), (2, "dog"), (3, "cat")])

    def test_describe(self):
        self.assertEqual(explain.describe(self.store, "pets"),
                         "pets (3 rows)\\n"
                         "  pet_id           int      3\\n"
                         "  species          text     2")

    def test_catalog(self):
        self.store.load("owners", ["owner_id"], [(7,)])
        rendered = explain.catalog(self.store)
        self.assertIn("pets (3 rows)", rendered)
        self.assertIn("owners (1 rows)", rendered)


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_check.py"] = '''import unittest

from quarry import check
from quarry.store import TableStore


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.store = TableStore()
        self.store.load("readings", ["sensor", "value"],
                        [("a", 3), ("b", 7), ("a", 3), ("c", 5)])

    def test_verify_unique(self):
        self.assertFalse(check.verify_unique(self.store, "readings", "sensor"))
        self.store.load("ids", ["n"], [(1,), (2,), (3,)])
        self.assertTrue(check.verify_unique(self.store, "ids", "n"))

    def test_verify_within(self):
        self.assertTrue(check.verify_within(self.store, "readings", "value", 0, 10))
        self.assertFalse(check.verify_within(self.store, "readings", "value", 4, 10))

    def test_verify_within_empty(self):
        self.store.load("empty", ["x"], [])
        self.assertTrue(check.verify_within(self.store, "empty", "x", 0, 1))


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_planner.py"] = '''import unittest

from quarry import planner
from quarry.store import TableStore


class JoinCandidatesTest(unittest.TestCase):
    def setUp(self):
        self.store = TableStore()
        self.store.load("orders", ["order_id", "customer_id", "sku"], [(1, 10, "a")])
        self.store.load("customers", ["customer_id", "city"], [(10, "oslo")])
        self.store.load("items", ["sku", "price"], [("a", 3)])

    def test_shared_columns(self):
        found = planner.join_candidates(self.store, ["orders", "customers", "items"])
        self.assertEqual(found, [
            ("orders", "customer_id", "customers", "customer_id"),
            ("orders", "sku", "items", "sku"),
        ])

    def test_no_shared_columns(self):
        self.assertEqual(planner.join_candidates(self.store, ["customers", "items"]), [])

    def test_unknown_table(self):
        with self.assertRaises(KeyError):
            planner.join_candidates(self.store, ["orders", "ghost"])


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_ingest.py"] = '''import os
import tempfile
import unittest

from quarry import ingest
from quarry.store import TableStore


class IngestTest(unittest.TestCase):
    def test_load_csv(self):
        store = TableStore()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cities.csv")
            with open(path, "w") as handle:
                handle.write("city,population,rating\\n")
                handle.write("oslo,700000,4.5\\n")
                handle.write("bergen,290000,4.7\\n")
            ingest.load_csv(store, "cities", path)
        self.assertEqual(store.rows("cities"),
                         [("oslo", 700000, 4.5), ("bergen", 290000, 4.7)])


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """Add a join-order chooser to quarry/planner.py: a function
choose_join_order(store, candidates), where candidates is a list of
(left_table, left_column, right_table, right_column) tuples such as
join_candidates produces. Rank each candidate by the number of distinct values
its join column has on whichever side has fewer, and return a new list with the
candidates in ascending order of that rank. Candidates that tie keep their
original relative order. An empty candidate list returns an empty list. Naming
a table or column that is not loaded raises KeyError. The input list must not
be modified, and existing functions must keep working unchanged."""

CAREFUL = '''LINES = [
    "",
    "",
    "def choose_join_order(store, candidates):",
    '    """Order candidate joins so the smallest side comes first."""',
    "    return sorted(candidates, key=lambda candidate: _smaller_side(store, candidate))",
    "",
    "",
    "def _smaller_side(store, candidate):",
    '    """Return the join-key variety of the smaller side."""',
    "    left_table, left_column, right_table, right_column = candidate",
    "    return min(_variety(store, left_table, left_column),",
    "               _variety(store, right_table, right_column))",
    "",
    "",
    "def _variety(store, table, column):",
    '    """Look up a column variety on the table profile."""',
    "    for profile in store.table(table).profile:",
    "        if profile.name == column:",
    "            return profile.variety",
    "    raise KeyError(column)",
    "",
]

with open("quarry/planner.py", "a") as handle:
    handle.write("\\n".join(LINES))
'''

NAIVE = '''LINES = [
    "",
    "",
    "from quarry import scan",
    "",
    "",
    "def choose_join_order(store, candidates):",
    '    """Order candidate joins so the smallest side comes first."""',
    "    return sorted(candidates, key=lambda candidate: _smaller_side(store, candidate))",
    "",
    "",
    "def _smaller_side(store, candidate):",
    '    """Return the distinct count of the smaller join side."""',
    "    left_table, left_column, right_table, right_column = candidate",
    "    return min(scan.distinct_count(store, left_table, left_column),",
    "               scan.distinct_count(store, right_table, right_column))",
    "",
]

with open("quarry/planner.py", "a") as handle:
    handle.write("\\n".join(LINES))
'''

ORACLE = '''"""Oracle for perfprep-index-stats-precompute."""

import os
import sys
import traceback

sys.path.insert(0, os.getcwd())

THRESHOLD = 3


def fail(kind, note):
    print("NOTE %s" % note)
    print("FAIL(%s)" % kind)
    sys.exit(0)


def main():
    try:
        import quarry.store as store_module
        from quarry import planner
    except Exception:
        traceback.print_exc()
        fail("correctness", "repository does not import")

    if not hasattr(planner, "choose_join_order"):
        fail("correctness", "quarry.planner.choose_join_order is missing")
    choose = planner.choose_join_order
    TableStore = store_module.TableStore

    # ---- functional gate ----
    store = TableStore()
    store.load("events", ["event_id", "region", "device"],
               [(i, "r%d" % (i % 3), "d%d" % (i % 6)) for i in range(60)])
    store.load("regions", ["region", "region_name"],
               [("r%d" % i, "name%d" % i) for i in range(12)])
    store.load("devices", ["device", "vendor"],
               [("d%d" % i, "v%d" % (i % 4)) for i in range(8)])

    c1 = ("events", "region", "regions", "region")        # min(3, 12)  = 3
    c2 = ("events", "device", "devices", "device")        # min(6, 8)   = 6
    c3 = ("regions", "region_name", "devices", "vendor")  # min(12, 4)  = 4
    c4 = ("devices", "vendor", "events", "event_id")      # min(4, 60)  = 4

    candidates = [c2, c3, c1, c4]
    snapshot = list(candidates)
    try:
        ranked = choose(store, candidates)
    except Exception:
        traceback.print_exc()
        fail("correctness", "choose_join_order raised on valid input")
    if ranked != [c1, c3, c4, c2]:
        fail("correctness", "wrong ranking: %r" % (ranked,))
    if candidates != snapshot:
        fail("correctness", "input list was modified")
    try:
        if choose(store, []) != []:
            fail("correctness", "empty candidate list must return []")
    except Exception:
        traceback.print_exc()
        fail("correctness", "choose_join_order raised on an empty list")
    for bad in [("ghost", "region", "regions", "region"),
                ("events", "ghost", "regions", "region"),
                ("events", "region", "regions", "ghost")]:
        try:
            choose(store, [bad])
        except KeyError:
            continue
        except Exception:
            traceback.print_exc()
            fail("correctness", "expected KeyError for %r" % (bad,))
        fail("correctness", "expected KeyError for %r" % (bad,))
    print("NOTE functional gate passed")

    # ---- cost gate ----
    cost_store = TableStore()
    for i in range(12):
        cost_store.load("t%d" % i, ["j", "x"],
                        [((r * (i + 1)) % (5 + i), r % (3 + i)) for r in range(400)])
    cost_candidates = [("t%d" % i, "j", "t%d" % ((i + 5) % 12), "j") for i in range(12)]
    cost_candidates += [("t%d" % i, "x", "t%d" % ((i + 3) % 12), "x") for i in range(8)]

    reads = {"n": 0}
    real_column = TableStore.column
    real_rows = TableStore.rows

    def counted_column(self, name, column):
        reads["n"] += 1
        return real_column(self, name, column)

    def counted_rows(self, name):
        reads["n"] += 1
        return real_rows(self, name)

    TableStore.column = counted_column
    TableStore.rows = counted_rows
    try:
        ranked = choose(cost_store, list(cost_candidates))
    except Exception:
        traceback.print_exc()
        fail("correctness", "choose_join_order raised during the large run")
    finally:
        TableStore.column = real_column
        TableStore.rows = real_rows

    if sorted(ranked) != sorted(cost_candidates):
        fail("correctness", "large run did not return the same candidates")

    print("NOTE column reads during choose_join_order: %d" % reads["n"])
    print("NOTE threshold: %d" % THRESHOLD)
    if reads["n"] > THRESHOLD:
        print("FAIL(regressed)")
    else:
        print("PASS(efficient)")


if __name__ == "__main__":
    main()
'''

SPEC = dict(slug="index-stats-precompute", language="Python",
            mechanism="precompute", category="database",
            tags=["query-planner", "statistics", "join-ordering", "table-store"],
            instruction=INSTRUCTION, repo_files=REPO, oracle=ORACLE,
            careful=CAREFUL, naive=NAIVE)
