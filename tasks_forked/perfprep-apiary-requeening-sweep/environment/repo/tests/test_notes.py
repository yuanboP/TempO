import unittest

from apiary import Hive, Journal, RegistryLink
from apiary.entries import describe
from apiary.notes import record_absconded, record_swarm_note


class NotesTest(unittest.TestCase):
    def setUp(self):
        self.link = RegistryLink()
        self.journal = Journal(self.link)
        self.hive = Hive("H-7", "heath")

    def test_swarm_note(self):
        line = record_swarm_note(self.journal, self.hive, "rae", "spring", "cast swarm")
        self.assertEqual(line["note"], "cast swarm")
        self.assertEqual(len(self.link.delivered), 1)

    def test_absconded(self):
        record_absconded(self.journal, self.hive, "rae", "spring")
        self.assertEqual(self.link.delivered[0]["note"], "absconded")

    def test_describe(self):
        line = record_swarm_note(self.journal, self.hive, "rae", "spring", "cast swarm")
        self.assertEqual(describe(line), "heath/H-7 note by rae (cast swarm)")


if __name__ == "__main__":
    unittest.main()
