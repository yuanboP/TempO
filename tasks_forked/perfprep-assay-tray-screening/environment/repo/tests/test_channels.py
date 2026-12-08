import unittest

from assaylab.channels import Channel, ChannelNotReady
from assaylab.profiles import DEFAULT_PROFILE
from assaylab.samples import Sample


class ChannelTests(unittest.TestCase):
    def test_cold_channel_refuses_to_read(self):
        channel = Channel("lipid", DEFAULT_PROFILE)
        self.assertFalse(channel.ready)
        with self.assertRaises(ChannelNotReady):
            channel.read(Sample("A", "lipid", 3.0))

    def test_calibrated_channel_reads(self):
        channel = Channel("lipid", DEFAULT_PROFILE).calibrate()
        self.assertTrue(channel.ready)
        value = channel.read(Sample("A", "lipid", 4.0))
        self.assertAlmostEqual(value, 1.35 * 4.0 + 0.4 + 0.004 * 16.0, places=3)

    def test_unknown_family_rejected(self):
        with self.assertRaises(KeyError):
            Channel("plasma", DEFAULT_PROFILE).calibrate()

    def test_signal_is_clamped_to_span(self):
        channel = Channel("salt", DEFAULT_PROFILE).calibrate()
        high = channel.read(Sample("B", "salt", 400.0))
        edge = channel.read(Sample("B", "salt", 40.0))
        self.assertAlmostEqual(high, edge, places=6)


if __name__ == "__main__":
    unittest.main()
