import unittest

from grovekeep import fixtures
from grovekeep.mirror import CatalogueMirror
from grovekeep.registry import CatalogueLink


class MirrorTests(unittest.TestCase):
    def test_snapshot_reads_synced_manifest(self):
        link = CatalogueLink(fixtures.demo_store())
        mirror = CatalogueMirror()
        self.assertTrue(mirror.is_empty())
        mirror.sync(link)
        view = mirror.snapshot()
        self.assertEqual(len(view), 12)
        self.assertEqual(view.get("AMB-11").name, "Ambleside")
        self.assertIsNone(view.get("XX-000"))
        self.assertIn("KRN-09", view)

    def test_generation_advances(self):
        link = CatalogueLink(fixtures.demo_store())
        mirror = CatalogueMirror()
        self.assertEqual(mirror.sync(link), 1)
        self.assertEqual(mirror.sync(link), 2)

    def test_link_rejects_short_payload(self):
        link = CatalogueLink({"ZZZ-01": {"code": "ZZZ-01", "name": "Zed"}})
        with self.assertRaises(ValueError):
            link.pull_manifest()


if __name__ == "__main__":
    unittest.main()
