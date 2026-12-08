import unittest

from organloft.catalog import chapel_loft
from organloft.pipes import Pipe
from organloft.speech import load_for, rank_load, speech_pipe
from organloft.walk import iter_pipes, walk_enclosures


class SpeechTests(unittest.TestCase):
    def test_speech_pipe_is_deterministic(self):
        pipe = Pipe(name="a", length=240.0, diameter=10.0, mouths=2)
        self.assertEqual(speech_pipe(pipe), speech_pipe(pipe))
        self.assertGreater(speech_pipe(pipe), 0.0)

    def test_longer_pipe_takes_more_wind(self):
        short = Pipe(name="s", length=80.0, diameter=8.0)
        long = Pipe(name="l", length=400.0, diameter=8.0)
        self.assertGreater(speech_pipe(long), speech_pipe(short))

    def test_rank_load_matches_sum_of_pipes(self):
        loft = chapel_loft()
        expected = sum(speech_pipe(pipe) for pipe in iter_pipes(loft))
        self.assertAlmostEqual(rank_load(loft), expected)
        self.assertAlmostEqual(load_for(loft), expected)

    def test_rank_load_stable_on_second_call(self):
        loft = chapel_loft()
        first = rank_load(loft)
        second = rank_load(loft)
        self.assertEqual(first, second)

    def test_child_load_is_part_of_parent(self):
        loft = chapel_loft()
        gallery = loft.members[0]
        self.assertAlmostEqual(load_for(gallery), load_for(loft))
        first_div = gallery.members[0]
        self.assertLess(load_for(first_div), load_for(loft))

    def test_walk_enclosures_skips_pipes_and_is_preorder(self):
        loft = chapel_loft()
        names = [unit.name for unit in walk_enclosures(loft)]
        self.assertEqual(names[0], loft.name)
        self.assertEqual(names[1], loft.members[0].name)
        self.assertEqual(len(list(iter_pipes(loft))), 8)
        self.assertEqual(len(names), 10)
        for unit in walk_enclosures(loft):
            self.assertNotIsInstance(unit, Pipe)
