"""Single-sample entry point for callers that hold no bench of their own."""

from .bench import Bench


def assay(config, sample):
    """Return the reading for `sample` measured under `config`."""
    return Bench(config).run(sample)
