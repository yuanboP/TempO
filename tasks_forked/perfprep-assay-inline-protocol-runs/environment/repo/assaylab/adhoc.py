"""Working with protocol text that is not (yet) in a library."""

from __future__ import annotations

from typing import Dict, List

from . import compiler
from .samples import Sample


def assess_sample(source: str, sample: Sample) -> compiler.Verdict:
    """Assess ``sample`` against the protocol described by ``source``."""

    return compiler.compile_protocol(source).run(sample)


def channels_used(source: str) -> List[str]:
    """The channels a protocol source reads, in declaration order."""

    return list(compiler.compile_protocol(source).required)


def flags_declared(source: str) -> List[str]:
    """The flag names a protocol source declares, in declaration order."""

    return list(compiler.compile_protocol(source).flag_names)


def outline(source: str) -> Dict[str, object]:
    """A small summary of a protocol source, for the review screens."""

    protocol = compiler.compile_protocol(source)
    return {
        "channels": list(protocol.required),
        "flags": list(protocol.flag_names),
        "grades": sorted({rule.grade for rule in protocol.spec.grade_rules} | {protocol.default_grade}),
    }


def check(source: str) -> List[str]:
    """Return a list of problems with ``source``; empty when it is usable."""

    try:
        compiler.compile_protocol(source)
    except compiler.ProtocolError as exc:
        return [str(exc)]
    return []
