"""Small counter-desk helpers, one parcel at a time."""

from __future__ import annotations

import sys

from . import masks
from .parcels import parse_parcel

USAGE = "usage: python -m cadastre.cli <mask-expression> <parcel-code>"


def check_one(pattern: str, code: str) -> str:
    """Answer a single walk-in question about one code and one expression."""
    return masks.explain(pattern, code)


def check_line(pattern: str, line: str) -> str:
    """Same question, but the clerk pasted a whole roll line."""
    parcel = parse_parcel(line)
    return masks.explain(pattern, parcel.code)


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 2:
        print(USAGE)
        return 2
    print(check_one(argv[0], argv[1]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
