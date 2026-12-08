"""Ruled tally board used to enter wagons at the staithe."""

from dataclasses import dataclass

from staithe.wagon import wagon_ink


@dataclass
class DetachedFace:
    wagon_id: str
    chaldrons: int
    pegs: list
    binding: int
    face: str


class TallyBoard:
    def __init__(self, pegs, binding, stamp):
        self.pegs = pegs
        self.binding = binding
        self.stamp = stamp
        self.face = None
        self.wagon_id = None
        self.chaldrons = None
        self._blank = [row[:] for row in pegs]


def rule_board(yard):
    rows = max(8, yard.spout_count * 4)
    cols = max(12, len(yard.berth_names) * 6)
    pegs = []
    for r in range(rows):
        row = []
        for c in range(cols):
            mark = (yard.seal_seed * (r + 3) + (c + 1) * 17) % 97
            row.append(mark)
        pegs.append(row)
    stamp = 0
    for r, row in enumerate(pegs):
        for c, mark in enumerate(row):
            stamp = (stamp * 33 + mark + r * cols + c) % 1_000_003
    stamp = (stamp + yard.seal_seed * 19) % 1_000_003
    return TallyBoard(pegs=pegs, binding=stamp, stamp=stamp)


def wipe_board(board):
    board.pegs = [row[:] for row in board._blank]
    board.binding = board.stamp
    board.face = None
    board.wagon_id = None
    board.chaldrons = None


def fill_board(board, wagon, face):
    board.face = face
    board.wagon_id = wagon.id
    board.chaldrons = wagon.chaldrons
    ink = wagon_ink(wagon)
    rows = len(board.pegs)
    cols = len(board.pegs[0])
    span = min(rows, cols)
    for i in range(span):
        board.pegs[i][i] = (board.pegs[i][i] + ink + wagon.chaldrons + (hash_face(face))) % 97
        board.pegs[i][cols - 1 - (i % cols)] = (
            board.pegs[i][cols - 1 - (i % cols)] + ink * 2 + i
        ) % 97
    board.binding = (board.stamp + ink * 13 + wagon.chaldrons * 7 + hash_face(face) * 5) % 1_000_003


def hash_face(face):
    h = 0
    for ch in face:
        h = (h * 29 + ord(ch)) % 53
    return h


def read_face(board):
    return {
        "wagon_id": board.wagon_id,
        "chaldrons": board.chaldrons,
        "face": board.face,
        "pegs": [row[:] for row in board.pegs],
        "binding": board.binding,
    }


def detach_face(board):
    return DetachedFace(
        wagon_id=board.wagon_id,
        chaldrons=board.chaldrons,
        pegs=[row[:] for row in board.pegs],
        binding=board.binding,
        face=board.face,
    )
