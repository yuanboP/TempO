"""Tests for manifest files."""

import os
import tempfile
import unittest

from fixity.manifest import diff_manifests, load_manifest, write_manifest


class ManifestTest(unittest.TestCase):
    def test_roundtrip(self):
        entries = {"a.txt": "aa" * 32, "sub/b.txt": "bb" * 32}
        path = os.path.join(tempfile.mkdtemp(), "manifest.txt")
        write_manifest(entries, path)
        self.assertEqual(load_manifest(path), entries)

    def test_malformed_line(self):
        path = os.path.join(tempfile.mkdtemp(), "manifest.txt")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("not-a-manifest\n")
        with self.assertRaises(ValueError):
            load_manifest(path)

    def test_diff(self):
        old = {"a": "1", "b": "2", "c": "3"}
        new = {"b": "2", "c": "9", "d": "4"}
        added, removed, changed = diff_manifests(old, new)
        self.assertEqual(added, ["d"])
        self.assertEqual(removed, ["a"])
        self.assertEqual(changed, ["c"])


if __name__ == "__main__":
    unittest.main()
