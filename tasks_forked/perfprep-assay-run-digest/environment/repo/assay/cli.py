"""A very small command line for spot checks."""

import argparse

from .oneshot import evaluate_reading
from .readings import Reading
from .schedules import schedule_ids
from .stations import Station


def build_parser():
    parser = argparse.ArgumentParser(prog="assay")
    parser.add_argument("--schedule", required=True, choices=schedule_ids())
    parser.add_argument("--analyte", required=True)
    parser.add_argument("--value", required=True, type=float)
    parser.add_argument("--unit", default="mg/L")
    parser.add_argument("--station", default="UNKNOWN")
    parser.add_argument("--station-class", default="inland")
    parser.add_argument("--drift-ppm", default=0.0, type=float)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    station = Station(args.station, args.station_class, args.drift_ppm)
    reading = Reading(args.analyte, args.value, args.unit)
    verdict = evaluate_reading(args.schedule, reading, station)
    print("{0} {1} {2}".format(verdict.analyte, verdict.band, verdict.ceiling))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
