"""Operator-facing helpers for the single specimen on the bench right now."""

import argparse

from .probe import describe, read_absorbance
from .specimens import Specimen


def inspect(ident, window, raw_counts, nominal=0.0):
    specimen = Specimen(ident, window, raw_counts, nominal)
    return describe(specimen)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="assay-bench")
    parser.add_argument("ident")
    parser.add_argument("window")
    parser.add_argument("raw_counts", type=float)
    args = parser.parse_args(argv)
    specimen = Specimen(args.ident, args.window, args.raw_counts, 0.0)
    print("%s -> %.4f" % (specimen.ident, read_absorbance(specimen)))
    return 0
