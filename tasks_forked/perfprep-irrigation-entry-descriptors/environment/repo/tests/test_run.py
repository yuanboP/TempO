import unittest

from sluice.locator import compose
from sluice.run import IrrigationRun


def sample_run():
    return IrrigationRun(compose("h3", "north", 7, 12, "c"), "2031-04-02T06:00", "okonkwo")


class RunTest(unittest.TestCase):
    def test_parses_its_locator(self):
        run = sample_run()
        self.assertEqual(run.locator.gate, 12)
        self.assertEqual(run.locator_text.split("#")[0], "H3.NORTH/lat-7/gate-12")

    def test_record_returns_the_stored_entry(self):
        run = sample_run()
        entry = run.record(30, 1.5, "steady")
        self.assertIs(entry, run.entries[-1])
        self.assertEqual(entry["sequence"], 1)
        self.assertEqual(entry["minutes"], 30)
        self.assertEqual(entry["flow_rate"], 1.5)
        self.assertEqual(entry["note"], "steady")

    def test_sequences_increment(self):
        run = sample_run()
        for _ in range(4):
            run.record(10, 1.0)
        self.assertEqual([e["sequence"] for e in run.entries], [1, 2, 3, 4])

    def test_totals(self):
        run = sample_run()
        run.record(20, 2.0)
        run.record(10, 1.0)
        self.assertEqual(run.minutes_open(), 30)
        self.assertEqual(run.volume(), 50.0)


if __name__ == "__main__":
    unittest.main()
