"""Grades Press.slot_report.  Run with python3 from the repo root."""

import sys

import stencil
from stencil import grammar
from stencil.library import Library

CASES = [
    ("plain", "no placeholders at all\n", []),
    ("one", "BAY {bay}\n", ["bay"]),
    ("fallbacks", "{lot|--} {lot} {bay|0}\n", ["bay", "lot"]),
    (
        "groups",
        "[when hazmat]{un_code}[/when][each cartons]{carton_id} x{qty|1}[/each]",
        ["carton_id", "cartons", "hazmat", "qty", "un_code"],
    ),
    (
        "nested",
        "[each rows][when flag]{deep}[/when]{shallow}[/each]{top}",
        ["deep", "flag", "rows", "shallow", "top"],
    ),
    ("repeats", "{a}{a}{a}[when a]{b}[/when]", ["a", "b"]),
    (
        "order",
        "{zulu} {alpha}\n{mike}\n",
        ["alpha", "mike", "zulu"],
    ),
]

WORKLOAD_PLATES = {
    "w_one": stencil.PLATES["bay_tag"],
    "w_two": stencil.PLATES["pick_slip"],
    "w_three": stencil.PLATES["return_note"],
}

REPEATS = 20
THRESHOLD = 9


def fail(kind, message):
    print("oracle: %s" % message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def functional_gate():
    if not hasattr(stencil.Press, "slot_report"):
        fail("correctness", "Press has no slot_report method")
    library = Library({name: source for name, source, _ in CASES})
    press = stencil.Press(library)
    for name, _source, expected in CASES:
        try:
            got = press.slot_report(name)
        except Exception as exc:  # noqa: BLE001
            fail("correctness", "slot_report(%r) raised %r" % (name, exc))
        if not isinstance(got, list) or any(not isinstance(k, str) for k in got):
            fail("correctness", "slot_report(%r) returned %r, wanted a list of str" % (name, got))
        if got != expected:
            fail("correctness", "slot_report(%r) returned %r, wanted %r" % (name, got, expected))

    shipped = stencil.standard_press()
    if shipped.slot_report("blank_card") != []:
        fail("correctness", "slot_report on a plate with no placeholders must be []")
    for plate in ("bay_tag", "pick_slip", "return_note"):
        want = grammar.placeholder_names(shipped.library.source(plate))
        if shipped.slot_report(plate) != want:
            fail("correctness", "slot_report(%r) disagrees with the shipped plate" % (plate,))
        if shipped.slot_report(plate) != shipped.slot_report(plate):
            fail("correctness", "slot_report(%r) is not stable across calls" % (plate,))
    if shipped.print_label("bay_tag", {"bay": "12"}) != stencil.Press(
        shipped.library
    ).print_label("bay_tag", {"bay": "12"}):
        fail("correctness", "printing changed")


def measure():
    library = Library(WORKLOAD_PLATES)

    calls = {"n": 0}
    original = grammar.parse_layout

    def counted(source):
        calls["n"] += 1
        return original(source)

    grammar.parse_layout = counted
    try:
        press = stencil.Press(library)
        names = sorted(WORKLOAD_PLATES)
        for _ in range(REPEATS):
            for name in names:
                press.slot_report(name)
    finally:
        grammar.parse_layout = original
    return calls["n"]


def main():
    functional_gate()
    observed = measure()
    print("plate parses during workload: %d (threshold %d)" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
