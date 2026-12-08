import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from saltern.brine import BrineSpec
from saltern.cascade import bind_cascade
from saltern.desk import draw_pond, pond_within_band, preview_pond
from saltern.harvest import close_season
from saltern.house import Saltern
from saltern.ponds import Pond


def sample_spec(**overrides):
    fields = dict(
        variety="solar",
        intake_baume=8.0,
        target_baume=29.5,
        gypsum_cut=14.0,
        bittern_cut=26.0,
        wind_factor=1.0,
        sky="haze",
    )
    fields.update(overrides)
    return BrineSpec(**fields)


def sample_pond(name="north-1", **overrides):
    fields = dict(
        name=name,
        area_m2=1200.0,
        depth_cm=18.0,
        charge_m3=210.0,
        starting_baume=8.0,
        algae=False,
    )
    fields.update(overrides)
    return Pond(**fields)


class BindTests(unittest.TestCase):
    def test_unknown_variety(self):
        with self.assertRaises(ValueError):
            bind_cascade(sample_spec(variety="lagoon"))

    def test_unknown_sky(self):
        with self.assertRaises(ValueError):
            bind_cascade(sample_spec(sky="fog"))

    def test_intake_out_of_band(self):
        with self.assertRaises(ValueError):
            bind_cascade(sample_spec(intake_baume=1.0))

    def test_target_must_exceed_intake(self):
        with self.assertRaises(ValueError):
            bind_cascade(sample_spec(target_baume=7.0))

    def test_five_named_stages(self):
        plan = bind_cascade(sample_spec())
        names = [stage.name for stage in plan.stages]
        self.assertEqual(names, ["pickle", "lime", "gypsum", "make", "crystallizer"])

    def test_bind_is_deterministic(self):
        spec = sample_spec()
        a = bind_cascade(spec)
        b = bind_cascade(spec)
        self.assertEqual(a.stages, b.stages)
        self.assertEqual(a.rake_passes, b.rake_passes)
        self.assertEqual(a.harvest_baume, b.harvest_baume)

    def test_overcast_adds_a_rake(self):
        clear = bind_cascade(sample_spec(sky="clear"))
        over = bind_cascade(sample_spec(sky="overcast"))
        self.assertEqual(over.rake_passes, clear.rake_passes + 1)


class ApplyTests(unittest.TestCase):
    def test_ticket_fields(self):
        plan = bind_cascade(sample_spec())
        ticket = plan.apply(sample_pond())
        self.assertEqual(ticket.pond_name, "north-1")
        self.assertEqual(ticket.stages_run, 5)
        self.assertEqual(ticket.grade, "fine")
        self.assertGreater(ticket.harvested_kg, 0)
        self.assertGreater(ticket.hours, 0)

    def test_algae_washes_and_cuts_mass(self):
        plan = bind_cascade(sample_spec())
        clean = plan.apply(sample_pond(algae=False))
        dirty = plan.apply(sample_pond(name="north-2", algae=True))
        self.assertEqual(dirty.grade, "washed")
        self.assertLess(dirty.harvested_kg, clean.harvested_kg)

    def test_off_band_grade(self):
        plan = bind_cascade(sample_spec())
        ticket = plan.apply(sample_pond(starting_baume=14.5))
        self.assertEqual(ticket.grade, "off-band")

    def test_preview_agrees_with_apply(self):
        plan = bind_cascade(sample_spec())
        pond = sample_pond()
        preview = plan.preview(pond)
        ticket = plan.apply(pond)
        self.assertEqual(preview["hours"], ticket.hours)
        self.assertEqual(preview["harvested_kg"], ticket.harvested_kg)
        self.assertTrue(preview["in_band"])


class HouseTests(unittest.TestCase):
    def test_run_day_matches_plan(self):
        spec = sample_spec()
        ponds = [
            sample_pond("a"),
            sample_pond("b", area_m2=800.0, charge_m3=140.0),
            sample_pond("c", algae=True, starting_baume=7.5),
        ]
        house = Saltern(spec)
        self.assertEqual(house.run_day(ponds), [house.plan.apply(p) for p in ponds])

    def test_preview_day(self):
        spec = sample_spec()
        ponds = [sample_pond("a"), sample_pond("b", depth_cm=24.0)]
        house = Saltern(spec)
        self.assertEqual(house.preview_day(ponds), [house.plan.preview(p) for p in ponds])

    def test_hold_back_off_band(self):
        spec = sample_spec()
        keep = sample_pond("keep")
        drop = sample_pond("drop", starting_baume=12.5)
        house = Saltern(spec)
        self.assertEqual(house.hold_back([keep, drop]), [drop])

    def test_empty_day(self):
        house = Saltern(sample_spec())
        self.assertEqual(house.run_day([]), [])
        self.assertEqual(house.preview_day([]), [])
        self.assertEqual(house.hold_back([]), [])

    def test_rake_passes_from_plan(self):
        spec = sample_spec(sky="overcast", wind_factor=0.5)
        house = Saltern(spec)
        self.assertEqual(house.rake_passes(), house.plan.rake_passes)


class DeskTests(unittest.TestCase):
    def test_draw_pond_matches_fresh_plan(self):
        spec = sample_spec()
        pond = sample_pond()
        self.assertEqual(draw_pond(spec, pond), bind_cascade(spec).apply(pond))

    def test_preview_pond(self):
        spec = sample_spec()
        pond = sample_pond(depth_cm=22.0)
        self.assertEqual(preview_pond(spec, pond), bind_cascade(spec).preview(pond))

    def test_pond_within_band(self):
        spec = sample_spec()
        self.assertTrue(pond_within_band(spec, sample_pond()))
        self.assertFalse(pond_within_band(spec, sample_pond(starting_baume=3.0)))


class SeasonTests(unittest.TestCase):
    def test_close_season_sums_tickets(self):
        spec = sample_spec(variety="well", intake_baume=9.0, gypsum_cut=15.0)
        ponds = [
            sample_pond("east", charge_m3=180.0),
            sample_pond("west", charge_m3=240.0, algae=True),
        ]
        book = close_season(spec, ponds)
        self.assertEqual(book.variety, "well")
        self.assertEqual(len(book.tickets), 2)
        self.assertEqual(
            book.harvested_kg,
            round(sum(t.harvested_kg for t in book.tickets), 2),
        )
        self.assertEqual(
            book.bittern_m3,
            round(sum(t.bittern_m3 for t in book.tickets), 3),
        )

    def test_empty_season(self):
        book = close_season(sample_spec(), [])
        self.assertEqual(book.tickets, ())
        self.assertEqual(book.harvested_kg, 0.0)


if __name__ == "__main__":
    unittest.main()
