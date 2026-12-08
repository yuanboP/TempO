import unittest

from assaylab.config import inventory, load_bench, load_run
from assaylab.cli import render
from assaylab.link import UnknownInstrument


DOCUMENT = {
    "instruments": ["AA-114", "UV-401"],
    "samples": [
        "P-2,AA-114,aqueous,1",
        "P-1,UV-401,aqueous,0",
    ],
}


class ConfigTests(unittest.TestCase):
    def test_wiring_is_taken_from_the_document(self):
        bench = load_bench(DOCUMENT)
        self.assertEqual(bench.wired(), ("AA-114", "UV-401"))
        with self.assertRaises(UnknownInstrument):
            bench.link_for("GC-330")

    def test_bench_without_wiring_takes_the_whole_bus(self):
        self.assertIn("GC-336", load_bench({}))

    def test_inventory_lists_each_instrument(self):
        entries = inventory(DOCUMENT)
        self.assertEqual([entry["code"] for entry in entries], ["AA-114", "UV-401"])

    def test_load_run_parses_samples(self):
        _bench, samples = load_run(DOCUMENT)
        self.assertEqual([sample.sample_id for sample in samples], ["P-2", "P-1"])

    def test_render_mentions_every_sample(self):
        text = render(DOCUMENT)
        self.assertIn("P-1", text)
        self.assertIn("P-2", text)
        self.assertIn("minutes=", text)


if __name__ == "__main__":
    unittest.main()
