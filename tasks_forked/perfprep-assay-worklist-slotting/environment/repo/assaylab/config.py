"""Reading a run document and standing the bench up from it."""

from .bench import Bench, describe
from .samples import parse_samples


def load_bench(document):
    """Build the bench a run document asks for."""
    codes = document.get("instruments")
    if codes:
        return Bench(codes=list(codes))
    return Bench()


def inventory(document):
    """The capability table printed in the run banner."""
    codes = document.get("instruments") or []
    return [describe(code) for code in codes]


def load_run(document):
    """Bench plus accepted samples, ready for the scheduling screen."""
    bench = load_bench(document)
    samples = parse_samples(document.get("samples", []))
    return bench, samples
