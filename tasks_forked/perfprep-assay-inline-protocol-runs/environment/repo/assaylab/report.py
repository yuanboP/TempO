"""Turning verdicts into the numbers the bench sheets show."""

from __future__ import annotations

from typing import Dict, Iterable, List, Sequence

from .compiler import Verdict


def grade_counts(verdicts: Iterable[Verdict]) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    for verdict in verdicts:
        counts[verdict.grade] = counts.get(verdict.grade, 0) + 1
    return counts


def flag_counts(verdicts: Iterable[Verdict]) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    for verdict in verdicts:
        for flag in verdict.flags:
            counts[flag] = counts.get(flag, 0) + 1
    return counts


def channel_mean(verdicts: Sequence[Verdict], channel: str) -> float:
    values = [verdict.readings[channel] for verdict in verdicts if channel in verdict.readings]
    if not values:
        return 0.0
    return sum(values) / len(values)


def bench_sheet(verdicts: Sequence[Verdict]) -> List[str]:
    """One human readable line per verdict."""

    lines: List[str] = []
    for verdict in verdicts:
        flags = ",".join(verdict.flags) or "-"
        lines.append("%s %s %s" % (verdict.sample_id, verdict.grade, flags))
    return lines
