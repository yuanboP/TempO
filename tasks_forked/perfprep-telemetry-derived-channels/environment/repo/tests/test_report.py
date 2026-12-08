import unittest

from sondelink import Channel, FrameLayout, Group, channel_names, describe, parse_stream, summarise

CAPTURE = """
0, 2100, 450
1, 2120, 452
2, 2140, 449
"""


def layout():
    return FrameLayout(
        "mk2",
        [Channel("clock", "ms"), Group("env", [Channel("temp", "C", 0.01), Channel("rh", "pct", 0.1)])],
    )


class ReportTest(unittest.TestCase):
    def test_describe(self):
        text = describe(layout())
        self.assertIn("layout mk2", text)
        self.assertIn("env.temp", text)

    def test_channel_names(self):
        self.assertEqual(channel_names(layout()), ["clock", "env.temp", "env.rh"])

    def test_summarise(self):
        rows = summarise(layout(), parse_stream(CAPTURE), select=["env.temp"])
        self.assertEqual(len(rows), 1)
        name, low, mean, high = rows[0]
        self.assertEqual(name, "env.temp")
        self.assertAlmostEqual(low, 21.0)
        self.assertAlmostEqual(high, 21.4)
        self.assertAlmostEqual(mean, 21.2)


if __name__ == "__main__":
    unittest.main()
