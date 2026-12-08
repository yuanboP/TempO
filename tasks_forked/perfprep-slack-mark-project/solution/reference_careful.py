#!/usr/bin/env python3
"""Rewrite tidegate/slack.py with a plan-inverted projection."""

from pathlib import Path

Path("tidegate/slack.py").write_text(
    '''"""Slack-water cards: a keeper's written plan for a tide."""

from __future__ import annotations

from .plan import commissioned_plan


class Slack:
    """One slack water: marks painted on paddles mapped to notches."""

    def __init__(self, marks: dict[str, int]) -> None:
        self.marks = dict(marks)


class TideCard:
    """A sequence of slacks covering a tide."""

    def __init__(self, slacks) -> None:
        self.slacks = tuple(slacks)


def slack_from_pairs(pairs) -> Slack:
    return Slack(marks=dict(pairs))


def card_from_rows(rows) -> TideCard:
    return TideCard(slacks=[Slack(marks=dict(row)) for row in rows])


def all_marks(card: TideCard) -> list[str]:
    seen: list[str] = []
    for slack in card.slacks:
        for mark in slack.marks:
            if mark not in seen:
                seen.append(mark)
    return seen


def notch_total(card: TideCard) -> int:
    return sum(n for slack in card.slacks for n in slack.marks.values())


def project_card(yard, card):
    plan = commissioned_plan(yard)
    by_mark = {}
    for paddle, culvert in plan.items():
        by_mark[paddle.scribe] = culvert
        by_mark[paddle.key] = culvert
    projected = []
    for slack in card.slacks:
        row = {}
        for mark, notches in slack.marks.items():
            if mark not in by_mark:
                raise KeyError(mark)
            row[by_mark[mark].name] = notches
        projected.append(row)
    return projected
'''
)
print("applied careful project_card")
