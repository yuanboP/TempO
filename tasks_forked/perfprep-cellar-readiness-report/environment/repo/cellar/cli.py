"""The little command line the cellar keeper actually runs."""

import sys

from .book import CellarBook
from .inventory import Lot
from .racking import crowding, plan_racking
from .reports import drinking_window_report, restock_report, slipping_soon
from .summary import cellar_door_sheet

SAMPLE_LOTS = [
    Lot("LNG-19", "nebbiolo", 2019, 6),
    Lot("LOI-21", "chenin", 2021, 6, zone="cool"),
    Lot("RHN-16", "syrah", 2016, 6),
]


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    command = argv[0] if argv else "windows"
    as_of = int(argv[1]) if len(argv) > 1 else 2026

    book = CellarBook("home")
    bottles = [bottle for lot in SAMPLE_LOTS for bottle in lot.bottles()]

    if command == "sheet":
        for line in cellar_door_sheet(book.catalogue()):
            print(line)
    elif command == "windows":
        for row in drinking_window_report(book, bottles, as_of):
            print("%(varietal)-14s %(opens)d - %(closes)d" % row)
    elif command == "slipping":
        print(", ".join(slipping_soon(book, bottles, as_of)) or "nothing slipping")
    elif command == "restock":
        print(", ".join(restock_report(book, bottles, as_of)) or "nothing to restock")
    elif command == "racking":
        for zone, codes in sorted(plan_racking(book, bottles, as_of).items()):
            print("%-6s %3d  %.3f" % (zone, len(codes), crowding(book, bottles, as_of)[zone]))
    else:
        print("unknown command: %s" % command)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
