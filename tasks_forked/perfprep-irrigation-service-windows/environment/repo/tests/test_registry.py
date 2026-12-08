import unittest

from greenhouse import console
from tests.common import bench


class RegistryTest(unittest.TestCase):
    def test_catalogue_keys(self):
        zones, registry = bench(5)
        self.assertEqual(sorted(registry.catalogue()), [z.valve_id for z in zones])

    def test_descriptor_summary(self):
        _, registry = bench(5)
        summary = console.inspect(registry, "v000")
        self.assertTrue(summary.startswith("v000@A flow=6 service="))

    def test_manifold_members(self):
        _, registry = bench(8)
        self.assertEqual(console.members(registry, "A"), ["v000", "v004"])

    def test_missing_valve(self):
        _, registry = bench(3)
        with self.assertRaises(KeyError):
            registry.descriptor("nope")


if __name__ == "__main__":
    unittest.main()
