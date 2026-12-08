"""Small operator commands run one at a time from the dome console."""

import sys

from .model import parse_queue
from .registry import limits_for, profile_for
from .reporting import band_coverage, settle_budget


def describe(key):
    """Human readable summary of a single instrument."""
    profile = profile_for(key)
    lines = ["%s aperture %d settle %ds" % (profile["key"], profile["aperture"], profile["settle"])]
    for name in sorted(profile["bands"]):
        band = profile["bands"][name]
        lines.append("  band %s %d-%d throughput %d" % (name, band["low"], band["high"], band["throughput"]))
    low, high = limits_for(key)["exposure"]
    lines.append("  exposure %d-%ds" % (low, high))
    return lines


def summarise(text):
    queue = parse_queue(text)
    lines = ["settle budget %ds" % settle_budget(queue)]
    for instrument, bands in sorted(band_coverage(queue).items()):
        lines.append("  %s %s" % (instrument, ",".join(bands)))
    return lines


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "describe":
        for line in describe(argv[1]):
            print(line)
        return 0
    for line in summarise(sys.stdin.read()):
        print(line)
    return 0
