#!/usr/bin/env python3
import io
import sys
import traceback
import unittest


def fail_correctness(msg=""):
    if msg:
        print(msg)
    print("FAIL(correctness)")
    sys.exit(1)


def run_existing_tests():
    loader = unittest.TestLoader()
    suite = loader.discover("tests")
    buf = io.StringIO()
    result = unittest.TextTestRunner(stream=buf, verbosity=0).run(suite)
    if not result.wasSuccessful():
        sys.stderr.write(buf.getvalue())
        fail_correctness()


def check_new_feature():
    try:
        from slateyard.advice import issue_agent_advice
        from slateyard.models import Bargain, Slab, Ticket
        from slateyard.royalty import issue_royalty_return
        from slateyard.sealing import walk_bargain
        from slateyard.tickets import issue_dock_tickets
        from slateyard.wharf import issue_wharf_note
    except Exception:
        traceback.print_exc()
        fail_correctness()

    empty = Bargain("s", 1, "v", "d", [])
    try:
        got = issue_dock_tickets(empty)
    except Exception:
        traceback.print_exc()
        fail_correctness()
    if list(got) != []:
        fail_correctness("empty bargain should yield no tickets")

    slabs = [
        Slab("M1", "Old Vein", "middle", 24, 12, 1, "even", "Pritchard"),
        Slab("M2", "Red Vein", "top", 20, 10, 1, "flecked", "Jones"),
        Slab("M3", "Hard Blue", "bottom", 18, 9, 1, "even", "Davies"),
    ]
    bargain = Bargain("Cwt-y-bugail", 7, "Mair", "Porthmadog", slabs)
    try:
        tickets = issue_dock_tickets(bargain)
    except Exception:
        traceback.print_exc()
        fail_correctness()

    if not hasattr(tickets, "__len__") or len(tickets) != 3:
        fail_correctness("expected one ticket per slab")

    expected_stamp = walk_bargain(list(bargain.slabs))
    if issue_wharf_note(bargain).stamp != expected_stamp:
        fail_correctness("wharf stamp mismatch")

    marks = []
    for slab, ticket in zip(slabs, tickets):
        if not isinstance(ticket, Ticket):
            fail_correctness("ticket type")
        if ticket.tally_mark != slab.tally_mark:
            fail_correctness("tally_mark")
        if ticket.vein != slab.vein:
            fail_correctness("vein")
        if ticket.length_in != slab.length_in:
            fail_correctness("length")
        if ticket.width_in != slab.width_in:
            fail_correctness("width")
        if ticket.thickness_in != slab.thickness_in:
            fail_correctness("thickness")
        if ticket.bargain_stamp != expected_stamp:
            fail_correctness("stamp does not match the bargain stamp")
        marks.append(ticket.tally_mark)

    if marks != ["M1", "M2", "M3"]:
        fail_correctness("order")
    if issue_royalty_return(bargain).stamp != expected_stamp:
        fail_correctness("royalty stamp")
    if issue_agent_advice(bargain).stamp != expected_stamp:
        fail_correctness("advice stamp")


def count_payloads():
    from slateyard.models import Bargain, Slab, Ticket
    from slateyard.tickets import issue_dock_tickets

    real = Slab.payload
    n = {"c": 0}

    def wrapped(self):
        n["c"] += 1
        return real(self)

    Slab.payload = wrapped

    workload = [
        Slab(f"W{i:02d}", "Old Vein", "middle", 20 + (i % 5), 10, 1, "even", "Pritchard")
        for i in range(20)
    ]
    bargain = Bargain("Cwmorthin", 99, "Elen", "Porthmadog", workload)
    try:
        tickets = issue_dock_tickets(bargain)
    except Exception:
        Slab.payload = real
        traceback.print_exc()
        fail_correctness()
    finally:
        Slab.payload = real

    if not hasattr(tickets, "__len__") or len(tickets) != 20:
        fail_correctness("workload ticket count")
    if any(not isinstance(t, Ticket) for t in tickets):
        fail_correctness("workload ticket type")

    observed = n["c"]
    threshold = 50
    return observed, threshold


def main():
    run_existing_tests()
    check_new_feature()
    observed, threshold = count_payloads()
    print(f"count={observed} threshold={threshold}")
    if observed <= threshold:
        print("PASS(efficient)")
        sys.exit(0)
    print("FAIL(regressed)")
    sys.exit(1)


if __name__ == "__main__":
    main()
