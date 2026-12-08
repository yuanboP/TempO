"""A thin console entry point used by the bench operators."""

import json
import sys

from .config import inventory, load_run
from .schedule import estimated_minutes, reagents_needed
from .worklist import loadings


def render(document):
    bench, samples = load_run(document)
    lines = []
    for entry in inventory(document):
        lines.append(
            "%s  channels=%d  dwell=%dms  reagents=%s"
            % (
                entry["code"],
                entry["channels"],
                entry["dwell_ms"],
                ",".join(entry["reagents"]),
            )
        )
    lines.append("")
    for loading in loadings(bench, samples):
        lines.append(
            "%s p%d %s (%dms)"
            % (
                loading.instrument,
                loading.priority,
                " ".join(loading.sample_ids),
                loading.dwell_ms,
            )
        )
    lines.append("")
    lines.append("minutes=%s" % estimated_minutes(bench, samples))
    lines.append("reagents=%s" % ",".join(reagents_needed(bench, samples)))
    return "\n".join(lines)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("usage: python -m assaylab.cli RUN.json")
        return 2
    with open(argv[0]) as handle:
        document = json.load(handle)
    print(render(document))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
