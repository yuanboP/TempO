"""Small shell front end: loomworks-cli <pattern> <pick>."""

import sys

from . import patterns, query, report


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("usage: loomworks <plain|twill|point> [pick]")
        return 2
    builders = {
        "plain": patterns.plain_weave,
        "twill": patterns.twill_2_2,
        "point": patterns.point_twill,
    }
    if argv[0] not in builders:
        print("unknown pattern %r" % argv[0])
        return 2
    draft = builders[argv[0]]()
    if len(argv) > 1:
        pick = int(argv[1])
        row = query.shed_of(draft, pick)
        print("".join("^" if up else "." for up in row))
        return 0
    for key, value in sorted(report.summary(draft).items()):
        print("%-14s %s" % (key, value))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
