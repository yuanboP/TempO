
"""The rules a profile is built from."""

from .entries import RejectedEntry


def positive_amount(entry):
    if entry.amount <= 0:
        raise RejectedEntry(f"{entry.id}: amount must be positive")


def known_account(entry):
    if not entry.account or not entry.account[0].isalpha():
        raise RejectedEntry(f"{entry.id}: account is not recognised")


def memo_present(entry):
    if not entry.memo.strip():
        raise RejectedEntry(f"{entry.id}: memo is required")


def amount_under(limit):
    def check(entry):
        if entry.amount > limit:
            raise RejectedEntry(f"{entry.id}: amount exceeds {limit}")
    return check


def account_prefix(prefix):
    def check(entry):
        if not entry.account.startswith(prefix):
            raise RejectedEntry(f"{entry.id}: account must start with {prefix}")
    return check


PROFILES = {
    "cash": [positive_amount, known_account, amount_under(10_000)],
    "payroll": [positive_amount, known_account, memo_present, account_prefix("p")],
    "capital": [positive_amount, known_account, amount_under(1_000_000)],
    "petty": [positive_amount, known_account, amount_under(250), memo_present],
    "transfer": [positive_amount, known_account, account_prefix("t")],
}
