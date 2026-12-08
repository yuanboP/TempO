import unittest

from organloft.catalog import assemble, chapel_loft
from organloft.pipes import Chest, Division, Gallery, Loft, Pipe, Rank, Stop
from organloft.walk import iter_pipes, walk_enclosures


class CatalogTests(unittest.TestCase):
    def test_chapel_shape(self):
        loft = chapel_loft()
        self.assertIsInstance(loft, Loft)
        self.assertEqual(len(loft.members), 1)
        self.assertIsInstance(loft.members[0], Gallery)
        division = loft.members[0].members[0]
        self.assertIsInstance(division, Division)
        chest = division.members[0]
        self.assertIsInstance(chest, Chest)
        stop = chest.members[0]
        self.assertIsInstance(stop, Stop)
        rank = stop.members[0]
        self.assertIsInstance(rank, Rank)
        self.assertIsInstance(rank.members[0], Pipe)

    def test_assemble_counts(self):
        loft = assemble(
            "desk",
            galleries=2,
            divisions=1,
            chests=1,
            stops=1,
            ranks=2,
            pipes=3,
        )
        pipes = list(iter_pipes(loft))
        self.assertEqual(len(pipes), 12)
        names = [unit.name for unit in walk_enclosures(loft)]
        self.assertEqual(names[0], "desk")
        self.assertIn("desk/g1", names)
        self.assertIn("desk/g2/d1/c1/s1/r2", names)
        self.assertEqual(len(set(names)), len(names))
        self.assertEqual(len({pipe.name for pipe in pipes}), len(pipes))
