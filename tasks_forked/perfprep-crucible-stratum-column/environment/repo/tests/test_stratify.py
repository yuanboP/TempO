import unittest

from crucible.fixtures import demo_batch, ragged_batch
from crucible.rules import StratumSpec, alloy_family, mass_band, shift_window
from crucible.stratify import factorise


class AxisRules(unittest.TestCase):
    def test_alloy_family_normalises(self):
        self.assertEqual(alloy_family(" NI718 "), "nickel")
        self.assertEqual(alloy_family("zz000"), "unclassified")

    def test_mass_bands_are_left_open(self):
        self.assertEqual(mass_band(24.999), "trace")
        self.assertEqual(mass_band(25.0), "light")
        self.assertEqual(mass_band(120.0), "standard")
        self.assertEqual(mass_band(399.999), "standard")
        self.assertEqual(mass_band(400.0), "heavy")

    def test_shift_windows(self):
        self.assertEqual(shift_window(0), "night")
        self.assertEqual(shift_window(2), "day")
        self.assertEqual(shift_window(9), "unlogged")


class Factorise(unittest.TestCase):
    def test_levels_in_first_sighting_order(self):
        spec = StratumSpec(("family",))
        codes, levels = factorise(ragged_batch(), spec)
        self.assertEqual(levels[0], ("nickel",))
        self.assertEqual(codes[0], 0)
        self.assertEqual(codes[1], 0)
        self.assertEqual(len(levels), len(set(levels)))

    def test_codes_index_levels(self):
        spec = StratumSpec(("family", "band"))
        batch = demo_batch(60)
        codes, levels = factorise(batch, spec)
        self.assertEqual(len(codes), len(batch))
        for position, code in enumerate(codes):
            self.assertEqual(levels[code], spec.key_for(batch[position]))

    def test_empty_batch(self):
        from crucible.models import Batch

        codes, levels = factorise(Batch("D-EMPTY", []), StratumSpec(("family",)))
        self.assertEqual(codes, ())
        self.assertEqual(levels, ())


class Grouping(unittest.TestCase):
    def test_partitions_cover_the_batch(self):
        batch = demo_batch(80)
        grouped = batch.grouped(StratumSpec(("family", "window")))
        covered = []
        for _name, members in grouped.partitions():
            covered.extend(members)
        self.assertEqual(sorted(covered), list(range(len(batch))))

    def test_label_at_matches_spec(self):
        batch = demo_batch(40)
        spec = StratumSpec(("furnace", "band"))
        grouped = batch.grouped(spec)
        for position in range(len(batch)):
            self.assertEqual(
                grouped.label_at(position), spec.render(spec.key_for(batch[position]))
            )

    def test_members_of_round_trips(self):
        batch = demo_batch(30)
        grouped = batch.grouped(StratumSpec(("family",)))
        name, members = grouped.partitions()[0]
        self.assertEqual(grouped.members_of(name), members)
        with self.assertRaises(KeyError):
            grouped.members_of("no such stratum")

    def test_bad_axis_rejected(self):
        with self.assertRaises(KeyError):
            StratumSpec(("family", "colour"))
        with self.assertRaises(ValueError):
            StratumSpec(())


if __name__ == "__main__":
    unittest.main()
