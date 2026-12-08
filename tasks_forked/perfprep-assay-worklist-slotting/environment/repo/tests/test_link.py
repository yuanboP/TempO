import unittest

from assaylab.bench import Bench, describe
from assaylab.link import UnknownInstrument, open_link, wired_codes


class LinkTests(unittest.TestCase):
    def test_profile_comes_back_populated(self):
        link = open_link("IC-220")
        self.assertTrue(link.is_ready())
        self.assertEqual(link.profile.channels, 3)
        self.assertEqual(link.profile.dwell_ms, 140)
        self.assertIn("carbonate", link.profile.reagents)

    def test_slot_labels_track_channels(self):
        link = open_link("GC-330")
        self.assertEqual(link.slot_labels(), ("GC-330:1", "GC-330:2"))

    def test_unknown_code_is_rejected(self):
        with self.assertRaises(UnknownInstrument):
            open_link("ZZ-000")

    def test_bench_hands_back_the_same_line(self):
        bench = Bench()
        self.assertIs(bench.link_for("AA-114"), bench.link_for("AA-114"))

    def test_bench_respects_its_wiring(self):
        bench = Bench(codes=["UV-401"])
        self.assertIn("UV-401", bench)
        with self.assertRaises(UnknownInstrument):
            bench.link_for("AA-114")

    def test_drop_picks_the_instrument_up_again(self):
        bench = Bench()
        first = bench.link_for("UV-401")
        bench.drop("UV-401")
        self.assertIsNot(first, bench.link_for("UV-401"))

    def test_describe_matches_the_profile(self):
        entry = describe("IC-224")
        self.assertEqual(entry["code"], "IC-224")
        self.assertEqual(entry["channels"], 6)
        self.assertEqual(entry["reagents"], ["carbonate"])

    def test_wired_codes_are_sorted(self):
        codes = wired_codes()
        self.assertEqual(codes, sorted(codes))


if __name__ == "__main__":
    unittest.main()
