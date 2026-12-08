import unittest

from apiary import Hive, Journal, RegistryLink, entry_for


class JournalTest(unittest.TestCase):
    def setUp(self):
        self.link = RegistryLink()
        self.journal = Journal(self.link)
        self.hive = Hive("H-1", "orchard")

    def test_add_holds_the_line(self):
        self.journal.add(entry_for(self.hive, "inspect", "rae", "spring"))
        self.assertEqual(len(self.journal.entries), 1)
        self.assertEqual(len(self.journal.pending()), 1)
        self.assertEqual(self.link.delivered, [])

    def test_flush_hands_on(self):
        self.journal.add(entry_for(self.hive, "inspect", "rae", "spring"))
        self.assertEqual(self.journal.flush(), 1)
        self.assertEqual(len(self.link.delivered), 1)
        self.assertEqual(self.journal.pending(), [])

    def test_flush_with_nothing_waiting(self):
        self.assertEqual(self.journal.flush(), 0)
        self.assertEqual(self.link.delivered, [])

    def test_post_writes_and_hands_on(self):
        line = self.journal.post(entry_for(self.hive, "note", "rae", "spring", "hi"))
        self.assertEqual(line["kind"], "note")
        self.assertEqual(len(self.link.delivered), 1)
        self.assertEqual(self.journal.pending(), [])

    def test_lines_for(self):
        other = Hive("H-2", "orchard")
        self.journal.add(entry_for(self.hive, "inspect", "rae", "spring"))
        self.journal.add(entry_for(other, "inspect", "rae", "spring"))
        self.journal.flush()
        self.assertEqual(len(self.journal.lines_for("H-2")), 1)


if __name__ == "__main__":
    unittest.main()
