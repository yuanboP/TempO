import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from staithe.board import DetachedFace, fill_board, rule_board, wipe_board
from staithe.ledger import chaldrons_on_sheet, record_tips
from staithe.spout import assign_spouts
from staithe.wagon import Wagon
from staithe.yard import Yard


def sample_yard():
    return Yard("Dunston", 3, ("A", "B", "C"))


def sample_wagons():
    return [
        Wagon(id="W1", chaldrons=2, grade="best", colliery="Ryton"),
        Wagon(id="W2", chaldrons=3, grade="steam", colliery="Blaydon"),
        Wagon(id="W3", chaldrons=1, grade="nuts", colliery="Ryton"),
        Wagon(id="W4", chaldrons=4, grade="small", colliery="Wylam"),
    ]


class WagonTests(unittest.TestCase):
    def test_rejects_empty_id(self):
        with self.assertRaises(ValueError):
            Wagon(id="", chaldrons=2, grade="best")

    def test_rejects_unknown_grade(self):
        with self.assertRaises(ValueError):
            Wagon(id="W9", chaldrons=2, grade="peacock")


class SpoutTests(unittest.TestCase):
    def test_assigns_round_robin_berths(self):
        spouts = assign_spouts(4, ("A", "B"))
        self.assertEqual([s.berth for s in spouts], ["A", "B", "A", "B"])
        self.assertEqual(spouts[0].chute, "east")
        self.assertEqual(spouts[1].chute, "west")

    def test_spout_over_known_berth(self):
        yard = sample_yard()
        self.assertEqual(yard.spout_over("B").berth, "B")


class BoardTests(unittest.TestCase):
    def test_wipe_restores_ruled_pegs(self):
        yard = sample_yard()
        board = rule_board(yard)
        blank = [row[:] for row in board.pegs]
        fill_board(board, sample_wagons()[0], face="tip")
        self.assertNotEqual(board.pegs, blank)
        wipe_board(board)
        self.assertEqual(board.pegs, blank)
        self.assertIsNone(board.face)

    def test_faces_differ_by_kind(self):
        yard = sample_yard()
        wagon = sample_wagons()[0]
        a = rule_board(yard)
        b = rule_board(yard)
        fill_board(a, wagon, face="tip")
        fill_board(b, wagon, face="keel")
        self.assertNotEqual(a.pegs, b.pegs)
        self.assertNotEqual(a.binding, b.binding)


class YardTests(unittest.TestCase):
    def test_tip_returns_detached_tip_face(self):
        yard = sample_yard()
        wagon = sample_wagons()[0]
        face = yard.tip_wagon(wagon)
        self.assertIsInstance(face, DetachedFace)
        self.assertEqual(face.wagon_id, "W1")
        self.assertEqual(face.chaldrons, 2)
        self.assertEqual(face.face, "tip")
        self.assertEqual(yard.tipped_ids(), ["W1"])

    def test_mark_keel_loads_the_boat(self):
        yard = sample_yard()
        wagon = sample_wagons()[1]
        yard.berth_keel("Kestrel", "B", capacity=20)
        face = yard.mark_keel(wagon, "Kestrel")
        self.assertEqual(face.face, "keel")
        self.assertEqual(yard._keels["Kestrel"].loaded, 3)
        self.assertEqual(yard._keels["Kestrel"].wagon_ids, ["W2"])

    def test_mark_unknown_keel_fails(self):
        yard = sample_yard()
        with self.assertRaises(ValueError):
            yard.mark_keel(sample_wagons()[0], "Ghost")

    def test_note_trim_accepts_list(self):
        yard = sample_yard()
        face = yard.note_trim(sample_wagons()[2], "port")
        self.assertEqual(face.face, "trim")
        self.assertEqual(yard._trims, [("W3", "port")])

    def test_note_trim_rejects_nonsense(self):
        yard = sample_yard()
        with self.assertRaises(ValueError):
            yard.note_trim(sample_wagons()[0], "abeam")

    def test_sequence_of_entries_on_one_yard(self):
        yard = sample_yard()
        wagons = sample_wagons()
        yard.berth_keel("Kestrel", "A", capacity=30)
        t = yard.tip_wagon(wagons[0])
        k = yard.mark_keel(wagons[1], "Kestrel")
        n = yard.note_trim(wagons[2], "even")
        self.assertEqual([t.face, k.face, n.face], ["tip", "keel", "trim"])
        self.assertEqual(yard.tipped_ids(), ["W1"])
        self.assertNotEqual(t.pegs, k.pegs)
        self.assertNotEqual(k.binding, n.binding)

    def test_keel_capacity(self):
        yard = sample_yard()
        yard.berth_keel("Swallow", "C", capacity=3)
        yard.mark_keel(sample_wagons()[0], "Swallow")
        with self.assertRaises(ValueError):
            yard.mark_keel(sample_wagons()[1], "Swallow")


class LedgerTests(unittest.TestCase):
    def test_record_tips_matches_individual_tips(self):
        yard = sample_yard()
        wagons = sample_wagons()
        sheet = record_tips(yard, wagons)
        self.assertEqual(len(sheet), 4)
        self.assertEqual(chaldrons_on_sheet(sheet), 10)
        other = sample_yard()
        singles = [other.tip_wagon(w) for w in wagons]
        for a, b in zip(sheet, singles):
            self.assertEqual(a.pegs, b.pegs)
            self.assertEqual(a.binding, b.binding)
            self.assertEqual(a.face, "tip")


if __name__ == "__main__":
    unittest.main()
