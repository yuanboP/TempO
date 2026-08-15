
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
