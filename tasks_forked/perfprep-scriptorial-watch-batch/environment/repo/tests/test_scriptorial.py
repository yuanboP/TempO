
import unittest

from scriptorial import NotHeld, Repository, Store
from scriptorial.readingroom import held_locally, serve, serve_all
from scriptorial.watch import changed, fetch, watch

ENTRIES = {"MS.1": {"title": "Hours", "leaves": 120},
           "MS.2": {"title": "Psalter", "leaves": 88},
           "MS.3": {"title": "Bestiary", "leaves": 40}}


def repository():
    return Repository(ENTRIES)


def store(repo=None, warm=("MS.1", "MS.2")):
    repo = repo or repository()
    return Store(repo, {k: ENTRIES[k] for k in warm})


class TestRepository(unittest.TestCase):
    def test_get(self):
        self.assertEqual(repository().get("MS.2")["leaves"], 88)

    def test_not_held(self):
        with self.assertRaises(NotHeld):
            repository().get("MS.9")


class TestStore(unittest.TestCase):
    def test_cached(self):
        self.assertEqual(store().cached("MS.1")["title"], "Hours")
        self.assertIsNone(store().cached("MS.3"))

    def test_put_and_len(self):
        s = store()
        s.put("MS.3", ENTRIES["MS.3"])
        self.assertEqual(len(s), 3)


class TestReadingRoom(unittest.TestCase):
    def test_serve_from_store(self):
        self.assertEqual(serve(store(), "MS.1")["leaves"], 120)

    def test_serve_falls_through(self):
        s = store()
        self.assertEqual(serve(s, "MS.3")["leaves"], 40)
        self.assertIsNotNone(s.cached("MS.3"))

    def test_serve_all_skips_absent(self):
        self.assertEqual(len(serve_all(store(), ["MS.1", "MS.9"])), 1)

    def test_held_locally(self):
        self.assertEqual(held_locally(store(), ["MS.1", "MS.3"]), ["MS.1"])


class TestWatch(unittest.TestCase):
    def test_fetch(self):
        self.assertEqual(fetch(repository(), "MS.3")["leaves"], 40)

    def test_changed(self):
        s = store()
        self.assertFalse(changed(s, "MS.1"))
        s.put("MS.1", {"title": "Hours", "leaves": 999})
        self.assertTrue(changed(s, "MS.1"))

    def test_watch(self):
        s = store()
        self.assertEqual(watch(s, "MS.3")["leaves"], 40)


if __name__ == "__main__":
    unittest.main()
