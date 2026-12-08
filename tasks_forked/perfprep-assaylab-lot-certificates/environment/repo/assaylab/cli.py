"""A very small operator front end."""

import sys

from .bench import Bench
from .config import LabConfig, MethodLimits
from .panels import run_panel
from .samples import Sample


def demo_config():
    return LabConfig(
        ladder_points=6,
        blank_offset=0.02,
        limits={"uv": MethodLimits(0.0, 0.9), "ir": MethodLimits(0.0, 1.2)},
    )


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    config = demo_config()
    bench = Bench(config)
    samples = [
        Sample("D01", "uv", 0.31),
        Sample("D02", "ir", 0.44, 1.5),
        Sample("D03", "uv", 0.52),
    ]
    for reading in run_panel(bench, samples):
        print("{0}\t{1}\t{2}".format(reading.sample_id, reading.method, reading.value))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
