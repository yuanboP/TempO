import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

from staithe.board import fill_board, rule_board
from staithe.wagon import Wagon
from staithe.yard import Yard


def fail_correctness(msg):
    print(msg)
    print("FAIL(correctness)")
    raise SystemExit(0)


def pegs_of(face):
    if isinstance(face, dict):
        return face["pegs"]
    return face.pegs


def bind_of(face):
    if isinstance(face, dict):
        return face["binding"]
    return face.binding


def id_of(face):
    if isinstance(face, dict):
        return face["wagon_id"]
    return face.wagon_id


def chal_of(face):
    if isinstance(face, dict):
        return face["chaldrons"]
    return face.chaldrons


def face_of(face):
    if isinstance(face, dict):
        return face.get("face")
    return getattr(face, "face", None)


try:
    if not hasattr(Yard, "issue_keel_passes"):
        fail_correctness("missing issue_keel_passes")
    yard = Yard("Dunston", 3, ("A", "B", "C"))
    grades = ("best", "steam", "nuts", "small")
    wagons = [
        Wagon(id=f"W{i}", chaldrons=1 + (i % 4), grade=grades[i % 4], colliery="Ryton")
        for i in range(8)
    ]
    expected = []
    for wagon in wagons:
        board = rule_board(yard)
        fill_board(board, wagon, face="pass")
        expected.append(
            {
                "wagon_id": wagon.id,
                "chaldrons": wagon.chaldrons,
                "pegs": [row[:] for row in board.pegs],
                "binding": board.binding,
            }
        )
    got = yard.issue_keel_passes(wagons)
    if got is None:
        fail_correctness("no passes returned")
    got = list(got)
    if len(got) != len(wagons):
        fail_correctness("wrong number of passes")
    for exp, face in zip(expected, got):
        if id_of(face) != exp["wagon_id"] or chal_of(face) != exp["chaldrons"]:
            fail_correctness("pass identity mismatch")
        if pegs_of(face) != exp["pegs"]:
            fail_correctness("pegs mismatch")
        if bind_of(face) != exp["binding"]:
            fail_correctness("binding mismatch")
        kind = face_of(face)
        if kind is not None and kind != "pass":
            fail_correctness("face mismatch")
    first_pegs = pegs_of(got[0])
    second_copy = [row[:] for row in pegs_of(got[1])]
    if hasattr(first_pegs, "append"):
        first_pegs.append(["MUT"])
    if [row[:] for row in pegs_of(got[1])] != second_copy:
        fail_correctness("passes alias each other")
    saved = [row[:] for row in pegs_of(got[2])]
    saved_bind = bind_of(got[2])
    yard.tip_wagon(wagons[0])
    if [row[:] for row in pegs_of(got[2])] != saved or bind_of(got[2]) != saved_bind:
        fail_correctness("later entry rewrote a returned pass")
    trim = yard.note_trim(wagons[3], "port")
    if getattr(trim, "face", None) != "trim":
        fail_correctness("trim broken")
except Exception as exc:
    fail_correctness("exception: %s" % exc)

import staithe.board as board_mod
import staithe.yard as yard_mod
import staithe as staithe_pkg

orig = board_mod.rule_board
tally = {"count": 0}


def wrapped(*args, **kwargs):
    tally["count"] += 1
    return orig(*args, **kwargs)


board_mod.rule_board = wrapped
if getattr(yard_mod, "rule_board", None) is orig:
    yard_mod.rule_board = wrapped
if getattr(staithe_pkg, "rule_board", None) is orig:
    staithe_pkg.rule_board = wrapped

WORK = 24
THRESHOLD = 4
fresh = Yard("Gateshead", 4, ("N", "S", "E", "W"))
load = [
    Wagon(id="K%d" % i, chaldrons=1 + (i % 3), grade="best", colliery="Hexham")
    for i in range(WORK)
]
fresh.issue_keel_passes(load)
observed = tally["count"]
print("observed: %d" % observed)
print("threshold: %d" % THRESHOLD)
if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
