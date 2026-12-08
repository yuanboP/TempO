import unittest

from apiary import Apiary, Hive, Journal, RegistryLink
from apiary.inspections import (
    record_frame_audit,
    record_inspection_round,
    record_unmarked_queens,
)


def yard():
    api = Apiary("river")
    api.add(Hive("H-1", "river", queen_age_seasons=1, frames=10))
    api.add(Hive("H-2", "river", queen_age_seasons=4, frames=6))
    api.add(Hive("H-3", "river", temperament="hot", frames=7, marked=False))
    api.add(Hive("H-4", "river", queen_age_seasons=2, frames=9, marked=False))
    return api


class InspectionsTest(unittest.TestCase):
    def setUp(self):
        self.link = RegistryLink()
        self.journal = Journal(self.link)
        self.apiary = yard()

    def test_round_covers_every_hive(self):
        seen = record_inspection_round(self.journal, self.apiary, "rae", "spring")
        self.assertEqual(seen, ["H-1", "H-2", "H-3", "H-4"])
        self.assertEqual(len(self.link.delivered), 4)

    def test_frame_audit_picks_short_hives(self):
        short = record_frame_audit(self.journal, self.apiary, "rae", "spring")
        self.assertEqual(short, ["H-2", "H-3"])
        self.assertEqual(len(self.link.delivered), 2)
        self.assertEqual(self.journal.entries[0]["note"], "frames=6")

    def test_unmarked_queens(self):
        found = record_unmarked_queens(self.journal, self.apiary, "rae", "spring")
        self.assertEqual(found, ["H-3", "H-4"])
        self.assertEqual(len(self.link.delivered), 2)

    def test_nothing_matching_leaves_the_registry_alone(self):
        calm = Apiary("calm", [Hive("H-9", "calm", frames=10)])
        found = record_frame_audit(self.journal, calm, "rae", "spring")
        self.assertEqual(found, [])
        self.assertEqual(self.link.delivered, [])


if __name__ == "__main__":
    unittest.main()
