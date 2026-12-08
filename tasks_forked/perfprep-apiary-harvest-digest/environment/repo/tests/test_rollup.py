import unittest

from apiary.bands import band_index
from apiary.cards import yard_walk
from apiary.rollup import idle_bands, roster_note, treatment_by_band, yield_by_band
from apiary.survey import ForageSurvey

from . import fixtures


class RollupTest(unittest.TestCase):
    def setUp(self):
        self.survey = ForageSurvey()
        self.hives = fixtures.roster()
        self.harvests = fixtures.harvests(self.hives)
        self.treatments = fixtures.treatments(self.hives)
        self.index = band_index(self.survey, self.hives)

    def test_yield_rows_are_sorted_and_total(self):
        rows = yield_by_band(self.survey, self.hives, self.harvests)
        self.assertEqual([r.band for r in rows], sorted(r.band for r in rows))
        self.assertEqual(sum(r.hive_count for r in rows), len(self.hives))
        self.assertEqual(
            sum(r.total_frames for r in rows),
            sum(r.frames for r in self.harvests),
        )

    def test_treatment_agents_are_deduplicated(self):
        rows = treatment_by_band(self.survey, self.hives, self.treatments)
        for row in rows:
            self.assertEqual(row.agents, sorted(set(row.agents)))
        self.assertEqual(sum(r.hive_count for r in rows), len(self.hives))

    def test_idle_bands_are_a_subset(self):
        idle = idle_bands(self.survey, self.hives, self.harvests)
        bands = {r.band for r in yield_by_band(self.survey, self.hives, self.harvests)}
        self.assertTrue(set(idle).issubset(bands))

    def test_roster_note_names_the_band(self):
        h = self.hives[0]
        note = roster_note(self.survey, h)
        self.assertIn(h.hive_id, note)
        self.assertIn(self.index[h.hive_id], note)

    def test_yard_walk_is_ordered(self):
        cards = yard_walk(self.survey, self.hives, self.harvests)
        self.assertEqual(
            [c["hive_id"] for c in cards], sorted(h.hive_id for h in self.hives)
        )
        for card in cards:
            self.assertEqual(card["band"], self.index[card["hive_id"]])

    def test_unknown_harvest_rows_are_ignored(self):
        extra = list(self.harvests) + [fixtures.harvest_for_unknown()]
        rows = yield_by_band(self.survey, self.hives, extra)
        self.assertEqual(
            sum(r.total_frames for r in rows),
            sum(r.frames for r in self.harvests),
        )


if __name__ == "__main__":
    unittest.main()
