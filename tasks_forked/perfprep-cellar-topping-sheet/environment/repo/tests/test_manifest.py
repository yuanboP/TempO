import unittest

from barrelhouse.manifest import UnknownCask, snapshot
from tests.fixtures import ROWS, build_registry


class ManifestTest(unittest.TestCase):
    def test_snapshot_carries_every_row(self):
        manifest = snapshot(build_registry())
        self.assertEqual(len(manifest), len(ROWS))
        self.assertEqual(sorted(manifest.codes()), sorted(r["code"] for r in ROWS))

    def test_record_lookup(self):
        manifest = build_registry().manifest()
        self.assertEqual(manifest.record("A-03").ullage_mm, 13)

    def test_unknown_code(self):
        manifest = build_registry().manifest()
        with self.assertRaises(UnknownCask):
            manifest.record("Z-99")

    def test_in_rack(self):
        manifest = build_registry().manifest()
        self.assertEqual(
            sorted(r.code for r in manifest.in_rack("south")),
            ["B-01", "B-02", "B-03"],
        )

    def test_registry_manifest_is_stable(self):
        registry = build_registry()
        self.assertIs(registry.manifest(), registry.manifest())
        registry.invalidate()
        self.assertIsNot(registry.manifest(), None)


if __name__ == "__main__":
    unittest.main()
