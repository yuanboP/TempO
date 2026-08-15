
import unittest

from blobstore import Store, MissingBlob
from blobstore.dedup import groups
from blobstore.hashing import digest_of, short
from blobstore.packing import pack, unpack
from blobstore.report import entry, head_of, is_empty, label
from blobstore.space import savings, stored, unpacked


def build_entry(blob_id):
    return entry(build(), blob_id)


def build():
    store = Store()
    store.put("a", b"hello")
    store.put("b", b"worldly")
    store.put("c", b"hello")
    return store


class TestStore(unittest.TestCase):
    def test_read(self):
        self.assertEqual(build().read("a"), b"hello")

    def test_missing(self):
        with self.assertRaises(MissingBlob):
            build().read("nope")

    def test_ids_in_order(self):
        self.assertEqual(build().ids(), ["a", "b", "c"])

    def test_catalog(self):
        catalog = build().catalog()
        self.assertEqual(catalog["a"]["key"], catalog["c"]["key"])
        self.assertNotEqual(catalog["a"]["key"], catalog["b"]["key"])
        self.assertEqual(catalog["b"]["bytes"], 7)


class TestPacking(unittest.TestCase):
    def test_round_trip(self):
        self.assertEqual(unpack(pack(b"aaabbb")), b"aaabbb")


class TestDedup(unittest.TestCase):
    def test_groups(self):
        self.assertEqual(groups(build()), [["a", "c"]])


class TestSpace(unittest.TestCase):
    def test_unpacked(self):
        self.assertEqual(unpacked(build()), 17)

    def test_stored_and_savings(self):
        self.assertGreater(stored(build()), 0)
        self.assertIsInstance(savings(build()), float)


class TestReport(unittest.TestCase):
    def test_label(self):
        self.assertEqual(label("a", digest_of(b"hello")),
                         f"a ({short(digest_of(b'hello'))})")

    def test_entry(self):
        blob_id, digest, size = build_entry("a")
        self.assertEqual((blob_id, size), ("a", 5))
        self.assertEqual(digest, digest_of(b"hello"))

    def test_head_and_empty(self):
        self.assertEqual(head_of(build(), "a", 2), b"he")
        self.assertFalse(is_empty(build(), "a"))


if __name__ == "__main__":
    unittest.main()
