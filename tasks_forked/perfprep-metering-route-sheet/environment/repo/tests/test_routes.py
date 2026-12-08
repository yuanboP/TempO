import unittest

from tapline import registry, routes


class RoutesTest(unittest.TestCase):
    def test_route_ids_sorted(self):
        self.assertEqual(routes.route_ids(), sorted(routes.route_ids()))

    def test_stops_are_meters(self):
        for route_id in routes.route_ids():
            stops = routes.stops_for(route_id)
            self.assertEqual(len(stops), routes.stop_count(route_id))
            for stop in stops:
                self.assertIs(stop, registry.meter(stop.id))

    def test_unknown_route(self):
        with self.assertRaises(routes.UnknownRoute):
            routes.stops_for("R-99")

    def test_route_for_meter(self):
        first = routes.stops_for("R-01")[0]
        self.assertEqual(routes.route_for_meter(first.id), "R-01")
        self.assertIsNone(routes.route_for_meter("M-9999"))


if __name__ == "__main__":
    unittest.main()
