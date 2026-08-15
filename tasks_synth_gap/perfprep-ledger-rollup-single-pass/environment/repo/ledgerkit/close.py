"""Month-end close built on the roll framework."""

from decimal import Decimal

from .chart import root
from .rollup import Roll, sweep


class PeriodMovement(Roll):
    """Debit and credit movement per account within one period."""

    def __init__(self, period):
        self.period = period
        self.moved = {}

    def absorb(self, entry):
        if not entry.date.startswith(self.period):
            return
        debits, credits = self.moved.get(entry.account, (Decimal("0"), Decimal("0")))
        if entry.side == "debit":
            debits += entry.amount
        else:
            credits += entry.amount
        self.moved[entry.account] = (debits, credits)

    def settle(self):
        return dict(sorted(self.moved.items()))


class RootActivity(Roll):
    """Net movement per top-level account group within one period."""

    def __init__(self, period):
        self.period = period
        self.activity = {}

    def absorb(self, entry):
        if not entry.date.startswith(self.period):
            return
        group = root(entry.account)
        delta = entry.amount if entry.side == "debit" else -entry.amount
        self.activity[group] = self.activity.get(group, Decimal("0")) + delta

    def settle(self):
        return dict(sorted(self.activity.items()))


class UnbalancedDays(Roll):
    """Dates within one period whose postings do not balance."""

    def __init__(self, period):
        self.period = period
        self.deltas = {}

    def absorb(self, entry):
        if not entry.date.startswith(self.period):
            return
        delta = entry.amount if entry.side == "debit" else -entry.amount
        self.deltas[entry.date] = self.deltas.get(entry.date, Decimal("0")) + delta

    def settle(self):
        return sorted(date for date, delta in self.deltas.items() if delta != 0)


def close_period(journal, period):
    """Compute the close report for one period such as 2026-01."""
    movement, activity, unbalanced = sweep(
        journal,
        [PeriodMovement(period), RootActivity(period), UnbalancedDays(period)],
    )
    return {
        "period": period,
        "movement": movement,
        "activity": activity,
        "unbalanced": unbalanced,
    }
