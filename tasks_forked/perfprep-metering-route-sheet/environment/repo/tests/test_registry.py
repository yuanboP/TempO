import unittest

from tapline import registry


class RegistryTest(unittest.TestCase):
    def test_meter_lookup(self):
        m = registry.meter("M-0001")
        self.assertEqual(m.id, "M-0001")
        self.assertTrue(m.address)

    def test_unknown_meter(self):
        with self.assertRaises(registry.UnknownMeter):
            registry.meter("M-9999")

    def test_districts_partition_meters(self):
        total = sum(len(registry.meters_in(d)) for d in registry.districts())
        self.assertEqual(total, len(registry.all_meter_ids()))

    def test_accounts(self):
        for acc in registry.account_ids():
            self.assertTrue(registry.account_meters(acc))


if __name__ == "__main__":
    unittest.main()
