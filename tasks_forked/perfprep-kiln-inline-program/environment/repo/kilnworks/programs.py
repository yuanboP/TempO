"""Firing program sources and the compiled form the controller runs.

A program source is a small line oriented notation::

    # cone 04 bisque
    ramp 100 60
    hold 30
    repeat 2
      ramp 600 80
      hold 15
    end
    soak 1063 45 20

``ramp <target_c> <rate_c_per_hour>`` moves the chamber to a target,
``hold <minutes>`` keeps it where it is, ``soak <target_c> <rate> <minutes>``
is a ramp followed by a hold, and ``repeat <n> ... end`` blocks may nest.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Sequence, Tuple

AMBIENT_C = 20.0
SAMPLE_MINUTES = 1.0


class ProgramError(ValueError):
    """Raised when a program source cannot be compiled."""


@dataclass(frozen=True)
class Step:
    kind: str
    start_c: float
    end_c: float
    minutes: float

    @property
    def rate_c_per_hour(self) -> float:
        if self.minutes <= 0.0:
            return 0.0
        return (self.end_c - self.start_c) / self.minutes * 60.0


@dataclass(frozen=True)
class Program:
    steps: Tuple[Step, ...]
    curve: Tuple[Tuple[float, float], ...]
    digest: str

    @property
    def total_minutes(self) -> float:
        return round(sum(step.minutes for step in self.steps), 6)

    @property
    def peak_c(self) -> float:
        return max((step.end_c for step in self.steps), default=AMBIENT_C)

    @property
    def hold_minutes(self) -> float:
        return round(sum(s.minutes for s in self.steps if s.kind == "hold"), 6)


def source_key(source: str) -> str:
    """Stable identifier for a program source."""
    return hashlib.sha1(source.strip().encode("utf-8")).hexdigest()


def _tokenise(source: str) -> list:
    """Flatten a source into directives, unrolling ``repeat`` blocks."""
    out: list = []
    stack: list = []
    for lineno, raw in enumerate(source.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        head = parts[0].lower()
        if head == "repeat":
            if len(parts) != 2:
                raise ProgramError("line %d: repeat takes a count" % lineno)
            try:
                count = int(parts[1])
            except ValueError:
                raise ProgramError("line %d: bad repeat count %r" % (lineno, parts[1]))
            if count < 0:
                raise ProgramError("line %d: negative repeat count" % lineno)
            stack.append((count, []))
            continue
        if head == "end":
            if not stack:
                raise ProgramError("line %d: end without repeat" % lineno)
            count, body = stack.pop()
            target = stack[-1][1] if stack else out
            target.extend(body * count)
            continue
        target = stack[-1][1] if stack else out
        target.append((lineno, parts))
    if stack:
        raise ProgramError("unclosed repeat block")
    return out


def _numbers(lineno: int, parts: Sequence[str], count: int) -> list:
    if len(parts) != count + 1:
        raise ProgramError(
            "line %d: %s takes %d value(s)" % (lineno, parts[0], count)
        )
    values = []
    for raw in parts[1:]:
        try:
            values.append(float(raw))
        except ValueError:
            raise ProgramError("line %d: %r is not a number" % (lineno, raw))
    return values


def _steps(source: str) -> list:
    chamber = AMBIENT_C
    steps: list = []
    for lineno, parts in _tokenise(source):
        head = parts[0].lower()
        if head == "ramp":
            target, rate = _numbers(lineno, parts, 2)
            if rate <= 0.0:
                raise ProgramError("line %d: ramp rate must be positive" % lineno)
            minutes = abs(target - chamber) / rate * 60.0
            steps.append(Step("ramp", chamber, target, minutes))
            chamber = target
        elif head == "hold":
            (minutes,) = _numbers(lineno, parts, 1)
            if minutes < 0.0:
                raise ProgramError("line %d: hold must not be negative" % lineno)
            steps.append(Step("hold", chamber, chamber, minutes))
        elif head == "soak":
            target, rate, minutes = _numbers(lineno, parts, 3)
            if rate <= 0.0:
                raise ProgramError("line %d: soak rate must be positive" % lineno)
            if minutes < 0.0:
                raise ProgramError("line %d: soak must not be negative" % lineno)
            steps.append(
                Step("ramp", chamber, target, abs(target - chamber) / rate * 60.0)
            )
            chamber = target
            steps.append(Step("hold", chamber, chamber, minutes))
        else:
            raise ProgramError("line %d: unknown directive %r" % (lineno, parts[0]))
    if not steps:
        raise ProgramError("program has no directives")
    return steps


def _sample(steps: Sequence[Step]) -> Tuple[Tuple[float, float], ...]:
    points: list = []
    clock = 0.0
    for step in steps:
        ticks = int(step.minutes // SAMPLE_MINUTES)
        span = step.end_c - step.start_c
        for i in range(ticks):
            offset = i * SAMPLE_MINUTES
            fraction = offset / step.minutes if step.minutes else 0.0
            points.append(
                (round(clock + offset, 4), round(step.start_c + span * fraction, 4))
            )
        clock += step.minutes
    points.append((round(clock, 4), round(steps[-1].end_c, 4)))
    return tuple(points)


def compile_program(source: str) -> Program:
    """Compile *source* into a :class:`Program` with a sampled curve."""
    steps = _steps(source)
    return Program(tuple(steps), _sample(steps), source_key(source))


def from_source(source: str) -> Program:
    """Return the program described by *source*."""
    return compile_program(source)
