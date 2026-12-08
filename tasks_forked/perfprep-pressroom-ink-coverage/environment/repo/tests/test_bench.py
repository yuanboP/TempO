import unittest

from pressroom.bench import MakereadyBench


class BenchTests(unittest.TestCase):
    def setUp(self):
        self.bench = MakereadyBench()

    def test_lease_yields_makeready(self):
        with self.bench.lease("quarto") as mk:
            self.assertEqual(mk.plate_key, "quarto/133/48x64")

    def test_returned_after_block(self):
        with self.bench.lease("folio"):
            self.assertEqual(self.bench.idle_count("folio"), 0)
        self.assertEqual(self.bench.idle_count("folio"), 1)

    def test_scratch_is_clean_on_lease(self):
        with self.bench.lease("quarto") as mk:
            mk.note("a")
        with self.bench.lease("quarto") as mk:
            self.assertEqual(mk.scratch, [])

    def test_served_counts_leases(self):
        for _ in range(3):
            with self.bench.lease("quarto"):
                pass
        self.assertEqual(self.bench.served(), 3)

    def test_warm(self):
        self.bench.warm("folio")
        self.assertEqual(self.bench.idle_count("folio"), 1)
        self.bench.warm("folio")
        self.assertEqual(self.bench.idle_count("folio"), 1)

    def test_clear(self):
        self.bench.warm("folio")
        self.bench.clear()
        self.assertEqual(self.bench.idle_count("folio"), 0)


if __name__ == "__main__":
    unittest.main()
