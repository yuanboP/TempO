import unittest

from vaultworks import catalog
from vaultworks.readers import ReaderPool, ShelfFault, mount_reader
from vaultworks.workspace import Workspace, fetch_folio, open_workspace, shared_workspace


class ReaderTests(unittest.TestCase):
    def test_reader_serves_its_own_shelf(self):
        reader = mount_reader("north-a")
        self.assertEqual(reader.read("NA-004")["shelf"], "north-a")

    def test_reader_refuses_other_shelves(self):
        reader = mount_reader("north-a")
        with self.assertRaises(ShelfFault):
            reader.read("SC-001")

    def test_released_reader_is_closed(self):
        reader = mount_reader("north-a")
        reader.release()
        with self.assertRaises(ShelfFault):
            reader.read("NA-004")

    def test_pool_hands_back_the_same_reader(self):
        pool = ReaderPool()
        self.assertIs(pool.lease("north-a"), pool.lease("north-a"))
        self.assertEqual(pool.mounted(), ("north-a",))


class WorkspaceTests(unittest.TestCase):
    def test_fetch_matches_the_register(self):
        desk = Workspace()
        entry = catalog.folio("NB-007")
        self.assertEqual(desk.fetch("NB-007")["title"], entry.title)
        self.assertEqual(desk.fetch("NB-007")["leaves"], entry.leaves)

    def test_desk_tracks_the_shelves_it_touched(self):
        desk = Workspace()
        desk.fetch("NA-001")
        desk.fetch("SC-002")
        desk.fetch("NA-003")
        self.assertEqual(desk.shelves_in_use(), ("north-a", "south-c"))

    def test_scoped_desk_puts_readers_back(self):
        with open_workspace() as desk:
            desk.fetch("NA-001")
            held = desk
        self.assertEqual(held.shelves_in_use(), ())

    def test_shared_desk_is_the_same_desk(self):
        self.assertIs(shared_workspace(), shared_workspace())

    def test_fetch_folio_matches_a_desk_fetch(self):
        self.assertEqual(fetch_folio("SC-005"), Workspace().fetch("SC-005"))


if __name__ == "__main__":
    unittest.main()
