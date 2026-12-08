"""The staithe yard: one working tally board, several kinds of entry."""

from staithe.board import detach_face, fill_board, rule_board, wipe_board
from staithe.keel import Keel
from staithe.spout import assign_spouts, spout_for_berth


class Yard:
    def __init__(self, name, spout_count, berth_names):
        if not name:
            raise ValueError("yard name is required")
        self.name = name
        self.spout_count = spout_count
        self.berth_names = tuple(berth_names)
        self.seal_seed = sum(ord(c) for c in name) + spout_count * 11
        self.spouts = assign_spouts(spout_count, self.berth_names)
        self._board = None
        self._tips = []
        self._keel_marks = []
        self._trims = []
        self._keels = {}

    def _working_board(self):
        if self._board is None:
            self._board = rule_board(self)
        return self._board

    def berth_keel(self, name, berth, capacity):
        if berth not in self.berth_names:
            raise ValueError("unknown berth")
        keel = Keel(name=name, berth=berth, capacity=capacity)
        self._keels[name] = keel
        return keel

    def tip_wagon(self, wagon):
        board = self._working_board()
        wipe_board(board)
        fill_board(board, wagon, face="tip")
        self._tips.append(wagon.id)
        return detach_face(board)

    def mark_keel(self, wagon, keel_name):
        if keel_name not in self._keels:
            raise ValueError("unknown keel")
        keel = self._keels[keel_name]
        keel.accept(wagon)
        board = self._working_board()
        wipe_board(board)
        fill_board(board, wagon, face="keel")
        self._keel_marks.append((wagon.id, keel_name))
        face = detach_face(board)
        return face

    def note_trim(self, wagon, list_side):
        if list_side not in ("port", "starboard", "even"):
            raise ValueError("unknown list")
        board = self._working_board()
        wipe_board(board)
        fill_board(board, wagon, face="trim")
        self._trims.append((wagon.id, list_side))
        return detach_face(board)

    def spout_over(self, berth):
        return spout_for_berth(self.spouts, berth)

    def tipped_ids(self):
        return list(self._tips)
