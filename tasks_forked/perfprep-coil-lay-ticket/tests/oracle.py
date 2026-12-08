#!/usr/bin/env python3
import io
import os
import sys
import traceback
import unittest

ROOT = os.path.abspath(os.getcwd())
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

THRESHOLD = 4

WORKLOAD = [
    ("hemp", 400, "S"),
    ("hemp", 1200, "Z"),
    ("hemp", 3000, "S"),
    ("sisal", 400, "Z"),
    ("sisal", 1500, "S"),
    ("sisal", 4000, "Z"),
    ("manila", 500, "S"),
    ("manila", 1800, "Z"),
    ("manila", 5000, "S"),
    ("coir", 800, "Z"),
    ("coir", 2000, "S"),
    ("coir", 5000, "Z"),
    ("nylon", 300, "S"),
    ("nylon", 1000, "Z"),
    ("nylon", 3000, "S"),
    ("dacron", 400, "Z"),
    ("dacron", 1200, "S"),
    ("dacron", 3000, "Z"),
    ("cotton", 200, "S"),
    ("cotton", 800, "Z"),
    ("cotton", 2500, "S"),
    ("flax", 300, "Z"),
    ("flax", 1000, "S"),
    ("flax", 3000, "Z"),
]


def _fail_correctness():
    print(f"observed=0 threshold={THRESHOLD}")
    print("FAIL(correctness)")
    return 1


def _yarns():
    from ropewalk.yarns import Yarn

    return [Yarn(fiber, tex, twist) for fiber, tex, twist in WORKLOAD]


def existing_tests_pass():
    buf = io.StringIO()
    suite = unittest.defaultTestLoader.discover("tests")
    result = unittest.TextTestRunner(stream=buf, verbosity=1).run(suite)
    if not result.wasSuccessful():
        sys.stderr.write(buf.getvalue())
        return False
    return True


def feature_holds():
    from ropewalk.catalog import mill_table
    from ropewalk.jack import press_card
    from ropewalk.strands import read_lay, ticket_note
    from ropewalk.walk import Walk
    from ropewalk.yarns import UnlaidYarn, Yarn

    table = mill_table()
    walk = Walk(table)
    if not hasattr(walk, "ticket_coil"):
        sys.stderr.write("Walk.ticket_coil is missing\n")
        return False

    yarns = _yarns()
    try:
        ticket = walk.ticket_coil(yarns)
    except Exception:
        traceback.print_exc()
        return False

    if ticket is None or not hasattr(ticket, "entries"):
        sys.stderr.write("ticket has no entries\n")
        return False

    try:
        entries = list(ticket.entries)
    except TypeError:
        sys.stderr.write("entries is not iterable\n")
        return False

    if len(entries) != len(yarns):
        sys.stderr.write("entries length mismatch\n")
        return False

    card = press_card(table)
    for yarn, line in zip(yarns, entries):
        spec = read_lay(yarn, card)
        note = ticket_note(yarn, spec)
        try:
            got_yarn = line.yarn
            got_spec = line.spec
            got_note = line.note
        except AttributeError:
            sys.stderr.write("ticket line missing yarn/spec/note\n")
            return False
        if got_yarn != yarn or got_spec != spec or got_note != note:
            sys.stderr.write("ticket line does not match the lay table\n")
            return False

    empty = walk.ticket_coil([])
    if list(empty.entries) != []:
        sys.stderr.write("empty yarns should yield empty entries\n")
        return False

    try:
        walk.ticket_coil([Yarn("hemp", 3, "S")])
    except UnlaidYarn:
        pass
    else:
        sys.stderr.write("expected UnlaidYarn\n")
        return False

    # a mixed order already covered by WORKLOAD; check a single-yarn ticket
    one = yarns[7]
    single = walk.ticket_coil([one])
    if len(list(single.entries)) != 1 or list(single.entries)[0].yarn != one:
        sys.stderr.write("single-yarn ticket is wrong\n")
        return False

    return True


def measure():
    import ropewalk.jack as jack_mod
    from ropewalk.catalog import mill_table
    from ropewalk.walk import Walk

    yarns = _yarns()
    table = mill_table()
    walk = Walk(table)

    real = jack_mod.press_card
    box = {"n": 0}

    def wrapped(table_arg):
        box["n"] += 1
        return real(table_arg)

    jack_mod.press_card = wrapped
    try:
        ticket = walk.ticket_coil(yarns)
        if len(list(ticket.entries)) != len(yarns):
            raise RuntimeError("ticket length changed under measure")
        return box["n"]
    finally:
        jack_mod.press_card = real


def main():
    try:
        ok = existing_tests_pass() and feature_holds()
    except Exception:
        traceback.print_exc()
        return _fail_correctness()
    if not ok:
        return _fail_correctness()
    try:
        observed = measure()
    except Exception:
        traceback.print_exc()
        return _fail_correctness()
    print(f"observed={observed} threshold={THRESHOLD}")
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
