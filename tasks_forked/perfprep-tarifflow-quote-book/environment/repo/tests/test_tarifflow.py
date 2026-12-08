
import unittest

from tarifflow import Source, Table, UnknownBand
from tarifflow.desk import fresh_table, moved, snapshot
from tarifflow.quoting import book, quote, total

LINES = ["a=1.5", "b=2.0", "c=0.25"]


def source():
    return Source(LINES)


class TestSource(unittest.TestCase):
    def test_read(self):
        self.assertEqual(dict(source().read())["b"], 2.0)

    def test_publish_moves_the_stamp(self):
        s = source()
        before = s.stamp()
        s.publish(["a=9"])
        self.assertNotEqual(s.stamp(), before)


class TestTable(unittest.TestCase):
    def test_rate(self):
        self.assertEqual(Table(source()).rate("a"), 1.5)

    def test_unknown(self):
        with self.assertRaises(UnknownBand):
            Table(source()).rate("z")

    def test_refresh_reports_nothing_moved(self):
        t = Table(source())
        self.assertFalse(t.refresh())

    def test_refresh_reloads_when_the_source_moves(self):
        s = source()
        t = Table(s)
        s.publish(["a=9.0"])
        self.assertTrue(t.refresh())
        self.assertEqual(t.rate("a"), 9.0)

    def test_bands(self):
        self.assertEqual(sorted(Table(source()).bands()), ["a", "b", "c"])


class TestQuoting(unittest.TestCase):
    def test_quote(self):
        self.assertEqual(quote(Table(source()), {"band": "a", "weight": 4}), 6.0)

    def test_book_skips_unknown(self):
        orders = [{"band": "a", "weight": 2}, {"band": "z", "weight": 1}]
        self.assertEqual(book(Table(source()), orders), [3.0, None])

    def test_total(self):
        self.assertEqual(total(Table(source()), [{"band": "b", "weight": 3}]), 6.0)


class TestDesk(unittest.TestCase):
    def test_fresh_table(self):
        self.assertEqual(fresh_table(source()).rate("c"), 0.25)

    def test_snapshot(self):
        self.assertEqual(snapshot(source())["a"], 1.5)

    def test_moved(self):
        s = source()
        t = Table(s)
        self.assertFalse(moved(t))
        s.publish(["a=1"])
        self.assertTrue(moved(t))


if __name__ == "__main__":
    unittest.main()
