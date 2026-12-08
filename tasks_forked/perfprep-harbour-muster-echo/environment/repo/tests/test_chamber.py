import unittest

from lockbook.chamber import ChamberLog
from lockbook.passage import Passage
from lockbook.sample import day_log


class ChamberTests(unittest.TestCase):
    def test_add_and_len(self):
        log = ChamberLog()
        log.add(Passage("A", "P", "NL", 1.0, 1, 1.0))
        self.assertEqual(len(log), 1)

    def test_rejects_plain_tuple(self):
        log = ChamberLog()
        with self.assertRaises(TypeError):
            log.add(("A", "P"))

    def test_echo_matches_muster_totals(self):
        log = day_log()
        echoed = log.echo("pool", "cargo_t", "total")
        muster = log.muster("pool")
        totals = muster.total("cargo_t")
        for i, passage in enumerate(log.passages()):
            mark = muster.stamp_at(i)
            self.assertEqual(echoed[i], totals[mark])

    def test_echo_peak_flag(self):
        log = day_log()
        echoed = log.echo("flag", "draught", "peak")
        self.assertEqual(len(echoed), len(log))
        self.assertEqual(echoed[0], echoed[1])


if __name__ == "__main__":
    unittest.main()
