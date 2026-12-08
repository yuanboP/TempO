"""One-shot tone curve lookup from a terminal."""

import sys

from . import profiles


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 3:
        return "usage: pressroom <press> <stock> <coverage>"
    press_id, stock_code, coverage = argv[0], argv[1], float(argv[2])
    curve = profiles.curve_for(press_id, stock_code)
    return "%.6f" % curve.at(coverage)


if __name__ == "__main__":
    print(main())
