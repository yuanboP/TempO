"""Firing programs and the segments they are made of."""

from dataclasses import dataclass
from typing import NamedTuple


@dataclass(frozen=True)
class Segment:
    label: str
    target_c: int
    ramp_c_per_hour: int
    soak_minutes: int
    repeat: int = 1


@dataclass(frozen=True)
class Program:
    name: str
    kiln_id: str
    segments: tuple


class Occurrence(NamedTuple):
    position: int
    occurrence: int
    segment: Segment


def expand_segments(program):
    out = []
    for position, segment in enumerate(program.segments):
        for occurrence in range(1, max(1, segment.repeat) + 1):
            out.append(Occurrence(position, occurrence, segment))
    return tuple(out)


class ProgramSyntaxError(ValueError):
    pass


def parse_program(text):
    name = None
    kiln_id = None
    segments = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        head, _, rest = line.partition(":")
        head = head.strip()
        rest = rest.strip()
        if head == "program":
            name = rest
        elif head == "kiln":
            kiln_id = rest
        elif head == "segment":
            fields = [part.strip() for part in rest.split(",")]
            if len(fields) not in (4, 5):
                raise ProgramSyntaxError("line %d: expected 4 or 5 fields" % lineno)
            repeat = int(fields[4]) if len(fields) == 5 else 1
            segments.append(
                Segment(fields[0], int(fields[1]), int(fields[2]), int(fields[3]), repeat)
            )
        else:
            raise ProgramSyntaxError("line %d: unknown key %r" % (lineno, head))
    if name is None or kiln_id is None:
        raise ProgramSyntaxError("program needs a name and a kiln")
    return Program(name, kiln_id, tuple(segments))
