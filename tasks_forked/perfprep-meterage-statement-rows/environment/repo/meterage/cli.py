"""A very small command line front end."""

import sys

from .billing import bill_accounts
from .readings import parse_readings
from .statements import catalog_summary, preview_line


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        for block in catalog_summary():
            print("%s %s %s" % (block["plan"], block["label"], block["sample"]))
        return 0
    if argv[0] == "quote" and len(argv) == 3:
        print(preview_line(argv[1], int(argv[2])))
        return 0
    if argv[0] == "bill":
        readings = parse_readings(sys.stdin.read().splitlines())
        for account, cents in sorted(bill_accounts(readings).items()):
            print("%s %d" % (account, cents))
        return 0
    print("usage: meterage [quote PLAN KWH | bill]")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
