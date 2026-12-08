import unittest

from placard import press, registry


class PressTest(unittest.TestCase):
    def setUp(self):
        registry.clear()

    def test_render_uses_values(self):
        text = press.render_plate(
            {"stock": "PLI-090", "values": {"title": "Kettle", "maker": "Unknown"}}
        )
        self.assertIn("title: KETTLE", text)
        self.assertIn("maker: Unknown", text)

    def test_missing_value_is_dashed(self):
        text = press.render_plate({"stock": "PLI-090", "values": {}})
        self.assertIn("gallery: --", text)

    def test_groups_are_indented(self):
        text = press.render_plate({"stock": "PLI-090", "values": {}})
        self.assertIn("[provenance]", text)
        self.assertIn("  credit:", text)

    def test_render_run(self):
        run = [
            {"stock": "VIT-140", "values": {}},
            {"stock": "WAL-220", "values": {}},
        ]
        self.assertEqual(len(press.render_run(run)), 2)


if __name__ == "__main__":
    unittest.main()
