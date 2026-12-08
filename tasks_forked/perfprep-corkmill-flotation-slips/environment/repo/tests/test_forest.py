import os
import tempfile
import unittest

from corkmill.forest import (
    bind_office,
    flotation_table,
    install_stand,
    pull_flotation_table,
    query_stand,
)
from corkmill.stopper import Stopper


class ForestOfficeTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        bind_office(self._tmp.name)
        install_stand(
            "alentejo-4",
            grade="flor",
            sink_limit=8,
            float_floor=0.82,
            moisture_cap=6.5,
            grain="tight",
        )

    def tearDown(self):
        self._tmp.cleanup()

    def test_query_stand_reads_the_page(self):
        page = query_stand("alentejo-4")
        self.assertEqual(page["grade"], "flor")
        self.assertEqual(page["sink_limit"], 8)

    def test_pull_builds_a_table(self):
        table = pull_flotation_table("alentejo-4")
        self.assertEqual(table.stand_id, "alentejo-4")
        self.assertEqual(table.grade, "flor")
        self.assertEqual(table.grain, "tight")
        self.assertAlmostEqual(table.float_floor, 0.82)

    def test_flotation_table_follows_the_stopper_stand(self):
        stopper = Stopper(
            mark="A1",
            stand_id="alentejo-4",
            buoyancy=0.9,
            moisture=5.0,
            diameter_mm=24,
            length_mm=45,
        )
        table = flotation_table(stopper)
        self.assertEqual(table.grade, "flor")

    def test_missing_stand_raises(self):
        with self.assertRaises(FileNotFoundError):
            pull_flotation_table("missing")

    def test_page_file_is_written(self):
        path = os.path.join(self._tmp.name, "alentejo-4.json")
        self.assertTrue(os.path.isfile(path))
