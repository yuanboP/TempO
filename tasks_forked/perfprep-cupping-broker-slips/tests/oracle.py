import sys
import traceback
import unittest

sys.path.insert(0, ".")


def fail_correctness(msg):
    print("correctness issue: {0}".format(msg))
    print("FAIL(correctness)")
    sys.exit(0)


def make_lot(i, cups=3):
    from tea_room.lot import LeafLot

    gardens = ("Castleton", "Kenilworth", "Dambatenne", "Margaret's Hope")
    grades = ("BOP", "OP", "Fngs", "Dust")
    return LeafLot(
        lot_id="WK-{0:03d}".format(i),
        garden=gardens[i % 4],
        grade=grades[i % 4],
        flush=1 + (i % 3),
        cups_needed=cups,
        dry_code=20 + i * 3,
        twist=5 + i,
        tip=10 + (i * 2),
    )


def expected_slip(room, lot):
    from tea_room.scores import score_infusion, score_leaf, score_liquor
    from tea_room.slips import BrokerSlip

    return BrokerSlip(
        lot_id=lot.lot_id,
        garden=lot.garden,
        grade=lot.grade,
        liquor=score_liquor(room, lot),
        infusion=score_infusion(room, lot),
        leaf=score_leaf(room, lot),
        flush=lot.flush,
    )


def patch_lay_tray():
    import tea_room.flight  # noqa: F401
    import tea_room.room  # noqa: F401
    import tea_room.showbox  # noqa: F401
    import tea_room.tray as tray_mod

    orig = tray_mod.lay_tray
    box = {"n": 0}

    def wrapped(*args, **kwargs):
        box["n"] += 1
        return orig(*args, **kwargs)

    for module in list(sys.modules.values()):
        if module is None:
            continue
        try:
            names = dir(module)
        except Exception:
            continue
        for name in names:
            try:
                if getattr(module, name, None) is orig:
                    setattr(module, name, wrapped)
            except Exception:
                pass
    return box


loader = unittest.TestLoader()
suite = loader.discover("tests", top_level_dir=".")
result = unittest.TextTestRunner(verbosity=0).run(suite)
if not result.wasSuccessful():
    fail_correctness("existing tests failed")

try:
    from tea_room.lot import LeafLot
    from tea_room.room import TastingRoom
    from tea_room.slips import BrokerSlip, issue_broker_slips
    from tea_room.tray import SeatError, seat_lot
except Exception:
    fail_correctness("import failed:\n{0}".format(traceback.format_exc()))

try:
    room = TastingRoom(width=10)
    empty = issue_broker_slips(room, [])
    if empty != []:
        fail_correctness("empty lots must return an empty list")

    lots = [make_lot(i) for i in range(6)]
    slips = issue_broker_slips(room, lots)
    if not isinstance(slips, list):
        fail_correctness("return type must be a list")
    if len(slips) != 6:
        fail_correctness("expected 6 slips, got {0}".format(len(slips)))
    for lot, slip in zip(lots, slips):
        if not isinstance(slip, BrokerSlip):
            fail_correctness("each item must be a BrokerSlip")
        want = expected_slip(room, lot)
        if slip != want:
            fail_correctness("slip mismatch for {0}: {1} != {2}".format(lot.lot_id, slip, want))

    wide = make_lot(40, cups=99)
    try:
        issue_broker_slips(room, [wide])
        fail_correctness("lot that cannot be seated must raise")
    except Exception as err:
        try:
            seat_lot(room.tray, wide)
            fail_correctness("seat_lot did not raise for the wide lot")
        except Exception as seat_err:
            if type(err) is not type(seat_err):
                fail_correctness(
                    "error type {0} != {1}".format(type(err).__name__, type(seat_err).__name__)
                )
            if not isinstance(err, SeatError):
                fail_correctness("expected SeatError, got {0}".format(type(err).__name__))
except Exception:
    fail_correctness("functional gate:\n{0}".format(traceback.format_exc()))

counter = patch_lay_tray()
workload_room = TastingRoom(width=12)
workload = [make_lot(i) for i in range(20)]
counter["n"] = 0
try:
    produced = issue_broker_slips(workload_room, workload)
except Exception:
    fail_correctness("workload raised:\n{0}".format(traceback.format_exc()))
if len(produced) != 20:
    fail_correctness("workload expected 20 slips")

observed = counter["n"]
threshold = 3
print("observed={0} threshold={1}".format(observed, threshold))
if observed <= threshold:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
