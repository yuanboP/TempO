#!/usr/bin/env python3
import sys
import traceback
import unittest


TICKET = (
    "stone: chalk\n"
    "layers: 4\n"
    "eye: 2\n"
    "damper: half\n"
    "poke: 3\n"
    "finish: quick\n"
)
ROUNDS = 24
THRESHOLD = 4


def fail_correctness(detail: str = "") -> None:
    if detail:
        print(detail)
    print("FAIL(correctness)")
    raise SystemExit(0)


def functional_gate() -> None:
    loader = unittest.TestLoader()
    suite = loader.discover("tests")
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=0).run(suite)
    if not result.wasSuccessful():
        fail_correctness("existing tests failed")

    from limeworks.book import BurnBook, house_book
    from limeworks.errors import EmptyTicket, MismatchedStone, UnknownStone
    from limeworks.kiln import Kiln
    from limeworks.stock import YardStock
    from limeworks.stone import StoneLoad

    if not hasattr(Kiln, "fire_ticket"):
        fail_correctness("Kiln.fire_ticket is missing")

    book = house_book()
    yard = YardStock()
    kiln = Kiln(book, yard)
    load = StoneLoad("chalk", 10.0, moisture_pct=5.0)

    try:
        sheet = kiln.fire_ticket(TICKET, load)
    except Exception as exc:
        fail_correctness(f"fire_ticket raised {exc!r}")

    filed = Kiln(BurnBook({"walk-in": TICKET}), YardStock())
    named = filed.fire("walk-in", load)
    if sheet != named:
        fail_correctness("fire_ticket sheet differs from a filed fire")

    if kiln.book.has("walk-in") or TICKET in kiln.book.names():
        fail_correctness("ticket was written into the book")
    before = list(kiln.book.names())
    kiln.fire_ticket(TICKET, load)
    if list(kiln.book.names()) != before:
        fail_correctness("book changed after fire_ticket")

    again = kiln.fire_ticket(TICKET, StoneLoad("chalk", 10.0, moisture_pct=5.0))
    if again != sheet:
        fail_correctness("repeated fire_ticket returned a different sheet")

    other = kiln.fire_ticket(
        "stone: limestone\nlayers: 3\neye: 1\ndamper: open\npoke: 2\nfinish: hydrate\n",
        StoneLoad("limestone", 9.0),
    )
    if other.stone_kind != "limestone" or other.finish_steps[1] != "slake":
        fail_correctness("hydrate ticket was not dressed")

    try:
        kiln.fire_ticket("# idle\n", load)
    except EmptyTicket:
        pass
    else:
        fail_correctness("empty ticket must raise EmptyTicket")

    try:
        kiln.fire_ticket("stone: gypsum\nlayers: 2\n", StoneLoad("gypsum", 3.0))
    except UnknownStone:
        pass
    else:
        fail_correctness("unknown stone must raise UnknownStone")

    try:
        kiln.fire_ticket(TICKET, StoneLoad("marble", 4.0))
    except MismatchedStone:
        pass
    else:
        fail_correctness("mismatched load must raise MismatchedStone")


def measure() -> int:
    import limeworks.dress as dress
    from limeworks.book import house_book
    from limeworks.kiln import Kiln
    from limeworks.stock import YardStock
    from limeworks.stone import StoneLoad

    seen = [0]
    real = dress.dress_charge

    def wrapped(source, yard):
        seen[0] += 1
        return real(source, yard)

    dress.dress_charge = wrapped

    kiln = Kiln(house_book(), YardStock())
    load = StoneLoad("chalk", 10.0, moisture_pct=5.0)
    for _ in range(ROUNDS):
        kiln.fire_ticket(TICKET, load)
    return seen[0]


def main() -> None:
    try:
        functional_gate()
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        fail_correctness("functional gate crashed")

    observed = measure()
    print(f"observed={observed} threshold={THRESHOLD}")
    if observed <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
