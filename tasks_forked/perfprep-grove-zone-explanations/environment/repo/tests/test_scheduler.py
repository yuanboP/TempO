import unittest

from grove.registry import RulesetRegistry
from grove.scheduler import (
    Scheduler,
    summarise_demand,
    wettest_first,
    zones_on_hold,
)
from grove.zones import Reading, Zone


SANDY = (
    "when moisture < 30 and temp > 18 then water 6\n"
    "when rain_mm > 4 then hold\n"
    "otherwise hold\n"
)
LOAM = (
    "when moisture < 20 then water 9\n"
    "otherwise hold\n"
)


def site():
    zones = [
        Zone("A1", "Front bed", SANDY, 12),
        Zone("A2", "Second bed", SANDY, 9),
        Zone("B1", "Back bed", LOAM, 20),
    ]
    readings = {
        "A1": Reading(moisture=12, temp=22),
        "A2": Reading(moisture=64, temp=22),
        "B1": Reading(moisture=8, temp=14),
    }
    return zones, readings


class SchedulerTest(unittest.TestCase):
    def test_plan_cycle(self):
        zones, readings = site()
        orders = Scheduler().plan_cycle(zones, readings)
        self.assertEqual(
            [(o.zone_id, o.action, o.minutes) for o in orders],
            [("A1", "water", 6), ("A2", "hold", 0), ("B1", "water", 9)],
        )

    def test_run_minutes(self):
        zones, readings = site()
        self.assertEqual(Scheduler().run_minutes(zones, readings), 15)

    def test_stagger_spreads_across_lanes(self):
        zones, readings = site()
        lanes = Scheduler().stagger(zones, readings, 2)
        self.assertEqual([[o.zone_id for o in lane] for lane in lanes],
                         [["B1"], ["A1"]])

    def test_registry_is_shared_when_given(self):
        zones, readings = site()
        registry = RulesetRegistry()
        Scheduler(registry).plan_cycle(zones, readings)
        self.assertEqual(len(registry), 2)


class ModuleHelpersTest(unittest.TestCase):
    def test_summarise_demand(self):
        zones, readings = site()
        registry = RulesetRegistry()
        self.assertEqual(
            summarise_demand(zones, readings, registry), {SANDY: 6, LOAM: 9}
        )

    def test_zones_on_hold(self):
        zones, readings = site()
        self.assertEqual(zones_on_hold(zones, readings, RulesetRegistry()), ["A2"])

    def test_wettest_first(self):
        zones, readings = site()
        self.assertEqual(
            wettest_first(zones, readings, RulesetRegistry()), ["B1", "A1", "A2"]
        )


if __name__ == "__main__":
    unittest.main()
