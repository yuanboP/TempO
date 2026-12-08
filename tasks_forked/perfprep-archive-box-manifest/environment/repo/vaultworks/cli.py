"""Counter clerk commands."""

import sys

from . import catalog
from .drafting import describe_folio, draft_condition_report, draft_transfer_note


def _lookup(argv):
    entry = describe_folio(argv[0])
    return "%(ref)s  %(shelf)s  %(title)s  %(leaves)d leaves  %(condition)s" % entry


def _report(argv):
    report = draft_condition_report(catalog.box(argv[0]))
    lines = ["box %s" % report["box"]]
    for row in report["flagged"]:
        lines.append("  %s  %s  %s" % (row["ref"], row["condition"], row["note"]))
    return "\n".join(lines)


def _note(argv):
    note = draft_transfer_note(catalog.box(argv[0]))
    return "box %(box)s  %(folios)d folios  %(leaves)d leaves" % note


COMMANDS = {"lookup": _lookup, "report": _report, "note": _note}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in COMMANDS:
        print("usage: vaultworks {%s} ARG" % "|".join(sorted(COMMANDS)))
        return 2
    print(COMMANDS[argv[0]](argv[1:]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
