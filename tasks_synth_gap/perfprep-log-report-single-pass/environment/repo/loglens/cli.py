"""Command line interface for loglens."""

import argparse

from . import nightly, stats


def main(argv=None):
    """Run one loglens command."""
    parser = argparse.ArgumentParser(prog="loglens")
    sub = parser.add_subparsers(dest="command", required=True)

    count = sub.add_parser("count", help="count entries at one level")
    count.add_argument("path")
    count.add_argument("level")

    service = sub.add_parser("service", help="count entries written by one service")
    service.add_argument("path")
    service.add_argument("name")

    services = sub.add_parser("services", help="list services seen in a log")
    services.add_argument("path")

    busiest = sub.add_parser("busiest", help="show the busiest hour of a log")
    busiest.add_argument("path")

    sweep = sub.add_parser("sweep", help="run the nightly sweep over a directory")
    sweep.add_argument("logdir")

    args = parser.parse_args(argv)
    if args.command == "count":
        print(stats.level_count(args.path, args.level))
    elif args.command == "service":
        print(stats.entries_for_service(args.path, args.name))
    elif args.command == "services":
        for name in stats.service_names(args.path):
            print(name)
    elif args.command == "busiest":
        hour = stats.busiest_hour(args.path)
        print("empty" if hour is None else hour)
    elif args.command == "sweep":
        status = nightly.sweep(args.logdir)
        for name in sorted(status):
            row = status[name]
            flagged = ",".join(row["flagged"]) or "-"
            print("%s %d %s" % (name, row["entries"], flagged))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
