"""Turns protocol source text into a runnable :class:`Protocol`.

Protocol source is line oriented.  Blank lines and ``#`` comments are ignored::

    require ph
    require turbidity
    scale turbidity 0.5
    offset ph -0.1
    flag ph > 8.2 as alkaline
    flag turbidity > 3.0 as cloudy
    grade cloudy alkaline -> reject
    grade cloudy -> rework
    default pass
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Mapping, Sequence, Tuple

from .samples import Sample


class ProtocolError(ValueError):
    """Raised when protocol source text cannot be turned into a protocol."""

    def __init__(self, line_no: int, message: str) -> None:
        super().__init__("line %d: %s" % (line_no, message))
        self.line_no = line_no


COMPARISONS: Dict[str, Callable[[float, float], bool]] = {
    ">": lambda a, b: a > b,
    "<": lambda a, b: a < b,
    ">=": lambda a, b: a >= b,
    "<=": lambda a, b: a <= b,
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
}


@dataclass(frozen=True)
class Adjustment:
    channel: str
    factor: float
    delta: float


@dataclass(frozen=True)
class FlagRule:
    name: str
    channel: str
    comparison: str
    threshold: float


@dataclass(frozen=True)
class GradeRule:
    flags: Tuple[str, ...]
    grade: str


@dataclass(frozen=True)
class ProtocolSpec:
    """The parsed, not yet linked, form of a protocol."""

    required: Tuple[str, ...]
    adjustments: Tuple[Adjustment, ...]
    flag_rules: Tuple[FlagRule, ...]
    grade_rules: Tuple[GradeRule, ...]
    default_grade: str


@dataclass(frozen=True)
class Verdict:
    """The outcome of running one protocol against one sample."""

    sample_id: str
    readings: Mapping[str, float]
    flags: Tuple[str, ...]
    grade: str

    def flagged(self, name: str) -> bool:
        return name in self.flags


def tokenize(source: str) -> List[Tuple[int, List[str]]]:
    """Split protocol source into ``(line_no, words)`` pairs."""

    lines: List[Tuple[int, List[str]]] = []
    for line_no, raw in enumerate(source.splitlines(), start=1):
        text = raw.split("#", 1)[0].strip()
        if not text:
            continue
        words = text.split()
        lines.append((line_no, words))
    return lines


def _number(line_no: int, word: str) -> float:
    try:
        return float(word)
    except ValueError:
        raise ProtocolError(line_no, "expected a number, got %r" % word) from None


def parse_protocol(lines: Sequence[Tuple[int, List[str]]]) -> ProtocolSpec:
    """Fold tokenized lines into a :class:`ProtocolSpec`."""

    required: List[str] = []
    scales: Dict[str, float] = {}
    offsets: Dict[str, float] = {}
    flag_rules: List[FlagRule] = []
    grade_rules: List[GradeRule] = []
    default_grade = "pass"

    for line_no, words in lines:
        head = words[0]
        if head == "require":
            if len(words) != 2:
                raise ProtocolError(line_no, "require takes one channel")
            if words[1] not in required:
                required.append(words[1])
        elif head == "scale":
            if len(words) != 3:
                raise ProtocolError(line_no, "scale takes a channel and a factor")
            scales[words[1]] = scales.get(words[1], 1.0) * _number(line_no, words[2])
        elif head == "offset":
            if len(words) != 3:
                raise ProtocolError(line_no, "offset takes a channel and a delta")
            offsets[words[1]] = offsets.get(words[1], 0.0) + _number(line_no, words[2])
        elif head == "flag":
            if len(words) != 6 or words[4] != "as":
                raise ProtocolError(line_no, "flag takes CHANNEL OP VALUE as NAME")
            if words[2] not in COMPARISONS:
                raise ProtocolError(line_no, "unknown comparison %r" % words[2])
            flag_rules.append(
                FlagRule(
                    name=words[5],
                    channel=words[1],
                    comparison=words[2],
                    threshold=_number(line_no, words[3]),
                )
            )
        elif head == "grade":
            if "->" not in words:
                raise ProtocolError(line_no, "grade needs -> GRADE")
            arrow = words.index("->")
            names = tuple(words[1:arrow])
            if not names or arrow != len(words) - 2:
                raise ProtocolError(line_no, "grade takes FLAG... -> GRADE")
            grade_rules.append(GradeRule(flags=names, grade=words[-1]))
        elif head == "default":
            if len(words) != 2:
                raise ProtocolError(line_no, "default takes one grade")
            default_grade = words[1]
        else:
            raise ProtocolError(line_no, "unknown directive %r" % head)

    channels = set(required)
    for channel in list(scales) + list(offsets):
        if channel not in channels:
            raise ProtocolError(0, "channel %r is adjusted but never required" % channel)
    for rule in flag_rules:
        if rule.channel not in channels:
            raise ProtocolError(0, "flag %r reads unrequired channel %r" % (rule.name, rule.channel))
    known_flags = {rule.name for rule in flag_rules}
    for rule in grade_rules:
        for name in rule.flags:
            if name not in known_flags:
                raise ProtocolError(0, "grade rule mentions undefined flag %r" % name)

    adjustments = tuple(
        Adjustment(channel=channel, factor=scales.get(channel, 1.0), delta=offsets.get(channel, 0.0))
        for channel in required
    )
    return ProtocolSpec(
        required=tuple(required),
        adjustments=adjustments,
        flag_rules=tuple(flag_rules),
        grade_rules=tuple(grade_rules),
        default_grade=default_grade,
    )


class Protocol:
    """A linked protocol, ready to be run against any number of samples."""

    def __init__(
        self,
        required: Tuple[str, ...],
        readers: Sequence[Tuple[str, Callable[[float], float]]],
        tests: Sequence[Tuple[str, Callable[[Mapping[str, float]], bool]]],
        grade_rules: Tuple[GradeRule, ...],
        default_grade: str,
        spec: ProtocolSpec,
    ) -> None:
        self.required = required
        self._readers = tuple(readers)
        self._tests = tuple(tests)
        self._grade_rules = grade_rules
        self.default_grade = default_grade
        self.spec = spec

    @property
    def flag_names(self) -> Tuple[str, ...]:
        return tuple(name for name, _ in self._tests)

    def run(self, sample: Sample) -> Verdict:
        readings: Dict[str, float] = {}
        for channel, reader in self._readers:
            readings[channel] = reader(sample.value(channel))
        flags: List[str] = []
        for name, test in self._tests:
            if test(readings):
                flags.append(name)
        found = set(flags)
        grade = self.default_grade
        for rule in self._grade_rules:
            if found.issuperset(rule.flags):
                grade = rule.grade
                break
        return Verdict(
            sample_id=sample.sample_id,
            readings=readings,
            flags=tuple(flags),
            grade=grade,
        )

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return "<Protocol channels=%s flags=%s>" % (
            ",".join(self.required),
            ",".join(self.flag_names),
        )


def link(spec: ProtocolSpec) -> Protocol:
    """Bind a parsed spec into callables that a sample can be pushed through."""

    readers: List[Tuple[str, Callable[[float], float]]] = []
    for adjustment in spec.adjustments:
        factor = adjustment.factor
        delta = adjustment.delta
        readers.append((adjustment.channel, lambda raw, f=factor, d=delta: raw * f + d))

    tests: List[Tuple[str, Callable[[Mapping[str, float]], bool]]] = []
    for rule in spec.flag_rules:
        compare = COMPARISONS[rule.comparison]
        channel = rule.channel
        threshold = rule.threshold
        tests.append(
            (rule.name, lambda readings, c=channel, t=threshold, op=compare: op(readings[c], t))
        )

    return Protocol(
        required=spec.required,
        readers=readers,
        tests=tests,
        grade_rules=spec.grade_rules,
        default_grade=spec.default_grade,
        spec=spec,
    )


def compile_protocol(source: str) -> Protocol:
    """Compile protocol source text into a :class:`Protocol`."""

    return link(parse_protocol(tokenize(source)))
