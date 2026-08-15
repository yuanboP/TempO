"""Journal and posting primitives."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from .chart import is_valid

SIDES = ("debit", "credit")


class PostingError(ValueError):
    """Raised when a posting is malformed."""


@dataclass(frozen=True)
class Entry:
    """One posting line in a journal."""

    date: str
    account: str
    side: str
    amount: Decimal
    code: str
    memo: str = ""


class Journal:
    """An append-only sequence of postings."""

    def __init__(self):
        self.entries = []

    def post(self, date, account, side, amount, code, memo=""):
        """Validate one posting and append it."""
        if not is_valid(account):
            raise PostingError(f"bad account name {account!r}")
        if side not in SIDES:
            raise PostingError(f"unknown side {side!r}")
        try:
            amount = Decimal(amount)
        except InvalidOperation as exc:
            raise PostingError(f"bad amount {amount!r}") from exc
        if amount < 0:
            raise PostingError("amounts are unsigned")
        if not code:
            raise PostingError("postings need a code")
        entry = Entry(date, account, side, amount, code, memo)
        self.entries.append(entry)
        return entry

    def accounts(self):
        """Sorted account names that have at least one posting."""
        return sorted({entry.account for entry in self.entries})
