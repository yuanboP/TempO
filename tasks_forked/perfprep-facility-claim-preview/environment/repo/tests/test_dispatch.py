import unittest

from zonecast.dispatch import Dispatcher, MissingHandler, Unrouted
from zonecast.loader import load_sheet

from .sheets import SITE


def echo(name):
    def handler(address, payload, params):
        return (name, address, payload, params)

    return handler


def full_dispatcher():
    registry = load_sheet(SITE)
    handlers = {
        rule.handler: echo(rule.handler) for rule in registry.rules()
    }
    return Dispatcher(registry, handlers)


class DispatchTests(unittest.TestCase):
    def test_send_reaches_the_heaviest_rule(self):
        got = full_dispatcher().send("north/riser-3/valve/07", 12)
        self.assertEqual(got[0], "north_riser_valves")
        self.assertEqual(got[3], {"point": "07"})

    def test_send_unrouted(self):
        with self.assertRaises(Unrouted):
            full_dispatcher().send("west/riser-1", 1)

    def test_missing_handler(self):
        registry = load_sheet(SITE)
        with self.assertRaises(MissingHandler):
            Dispatcher(registry, {}).send("north/riser-3/valve/07", 1)

    def test_send_many_collects_dropped(self):
        dispatcher = full_dispatcher()
        results = dispatcher.send_many(
            [
                ("north/riser-1/valve/02", 1),
                ("west/nothing", 2),
                ("roof/ahu-1/fan/speed", 3),
            ]
        )
        self.assertEqual([r[0] for r in results], ["valves", "roof_units"])
        self.assertEqual(dispatcher.dropped, ["west/nothing"])

    def test_bind(self):
        registry = load_sheet(SITE)
        dispatcher = Dispatcher(registry).bind("valves", echo("valves"))
        self.assertEqual(dispatcher.send("north/riser-1/valve/02", 0)[0], "valves")


if __name__ == "__main__":
    unittest.main()
