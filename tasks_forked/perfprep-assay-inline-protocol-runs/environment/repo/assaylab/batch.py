"""Running protocols over a set of samples."""

from __future__ import annotations

from typing import Dict, Iterable, List, Sequence

from . import adhoc
from .compiler import Verdict
from .library import ProtocolLibrary
from .samples import Sample


def run_named(library: ProtocolLibrary, name: str, samples: Sequence[Sample]) -> List[Verdict]:
    """Run the library protocol ``name`` over ``samples``, in order."""

    protocol = library.protocol(name)
    verdicts: List[Verdict] = []
    for sample in samples:
        verdicts.append(protocol.run(sample))
    return verdicts


def run_named_one(library: ProtocolLibrary, name: str, sample: Sample) -> Verdict:
    """Run the library protocol ``name`` over a single sample."""

    return library.protocol(name).run(sample)


def run_inline_one(source: str, sample: Sample) -> Verdict:
    """Run protocol source text over a single sample."""

    return adhoc.assess_sample(source, sample)


def run_matrix(
    library: ProtocolLibrary, names: Sequence[str], samples: Sequence[Sample]
) -> Dict[str, List[Verdict]]:
    """Run several library protocols over the same samples."""

    matrix: Dict[str, List[Verdict]] = {}
    for name in names:
        protocol = library.protocol(name)
        matrix[name] = [protocol.run(sample) for sample in samples]
    return matrix


def run_by_batch(
    library: ProtocolLibrary, name: str, samples: Sequence[Sample]
) -> Dict[str, List[Verdict]]:
    """Run a library protocol and group the verdicts by the sample's batch."""

    protocol = library.protocol(name)
    grouped: Dict[str, List[Verdict]] = {}
    for sample in samples:
        grouped.setdefault(sample.batch, []).append(protocol.run(sample))
    return grouped


def failing(
    library: ProtocolLibrary, name: str, samples: Sequence[Sample], passing_grade: str = "pass"
) -> List[Verdict]:
    """Verdicts from a library protocol whose grade is not ``passing_grade``."""

    protocol = library.protocol(name)
    return [
        verdict
        for verdict in (protocol.run(sample) for sample in samples)
        if verdict.grade != passing_grade
    ]


def sample_ids(verdicts: Iterable[Verdict]) -> List[str]:
    return [verdict.sample_id for verdict in verdicts]
