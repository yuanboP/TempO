import os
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
                handle.write("city,population,rating\n")
                handle.write("oslo,700000,4.5\n")
                handle.write("bergen,290000,4.7\n")
            ingest.load_csv(store, "cities", path)
        self.assertEqual(store.rows("cities"),
                         [("oslo", 700000, 4.5), ("bergen", 290000, 4.7)])


if __name__ == "__main__":
    unittest.main()
