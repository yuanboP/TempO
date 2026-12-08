
import unittest

from stagewatch import crest_table
from stagewatch.crest import highest_gauge
from tests.fixtures import WINDOW, build


class CrestTest(unittest.TestCase):
    def test_table_orders_by_request(self):
        _, _, archive = build()
        table = crest_table(archive, ["elham", "ashby", "brill"], WINDOW)
        self.assertEqual(list(table), ["elham", "ashby", "brill"])
        self.assertEqual(table["ashby"]["peak_stage"], 62.0)

    def test_repeated_ids_collapse(self):
        _, link, archive = build()
        table = crest_table(archive, ["brill", "brill", "corve"], WINDOW)
        self.assertEqual(list(table), ["brill", "corve"])
        self.assertEqual(link.traversals, 1)

    def test_highest_gauge(self):
        _, _, archive = build()
        table = crest_table(archive, ["ashby", "brill", "corve"], WINDOW)
        self.assertEqual(highest_gauge(table), "corve")

    def test_five_gauges_one_traversal(self):
        backend, link, archive = build()
        crest_table(archive, list(backend.gauge_ids()), WINDOW)
        self.assertEqual(link.traversals, 1)


if __name__ == "__main__":
    unittest.main()
