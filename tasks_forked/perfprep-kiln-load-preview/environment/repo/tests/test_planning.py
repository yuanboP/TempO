import unittest

from kilnworks import fixtures, kilns, planning, thermal, wares


class PlanWareTests(unittest.TestCase):
    def test_plan_ware_matches_the_model_path(self):
        kiln = fixtures.BISQUE_ROOM
        ware = fixtures.sample_wares(4)[2]
        model = thermal.build_kiln_model(kiln)
        atmosphere = kilns.atmosphere_for(kiln)
        self.assertEqual(
            planning.plan_ware(kiln, ware),
            planning.plan_with_model(model, atmosphere, ware),
        )

    def test_peak_is_capped_by_the_ceiling(self):
        ware = wares.Ware("t1", "porcelain", "tenmoku", 6.0, 900)
        plan = planning.plan_ware(fixtures.TEST_KILN, ware)
        self.assertEqual(plan.peak_c, 1240)
        self.assertEqual(plan.risk, "underfired")

    def test_bare_earthenware_soaks_least(self):
        bare = wares.Ware("t2", "earthenware", "bare", 4.0, 300)
        glazed = wares.Ware("t3", "earthenware", "tenmoku", 4.0, 300)
        kiln = fixtures.BISQUE_ROOM
        self.assertLess(
            planning.plan_ware(kiln, bare).soak_minutes,
            planning.plan_ware(kiln, glazed).soak_minutes,
        )

    def test_schedule_covers_every_piece(self):
        load = fixtures.sample_wares(7)
        schedule = planning.schedule_firing(fixtures.SALT_KILN, load)
        self.assertEqual(len(schedule.plans), 7)
        self.assertEqual(schedule.peak_c, max(p.peak_c for p in schedule.plans))
        self.assertGreater(schedule.total_minutes, 0)

    def test_cooldown_reports_one_entry_per_piece(self):
        load = fixtures.sample_wares(5)
        cooled = planning.simulate_cooldown(fixtures.BISQUE_ROOM, load)
        self.assertEqual(tuple(t for t, _ in cooled), tuple(w.tag for w in load))

    def test_hottest_band(self):
        load = fixtures.sample_wares(6)
        self.assertIn(planning.hottest_band(fixtures.BISQUE_ROOM, load), thermal.BANDS)


if __name__ == "__main__":
    unittest.main()
