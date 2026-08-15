"""Per-account totals over a journal."""

from decimal import Decimal


def debit_total(journal, account):
    """Sum of debit amounts posted to an account."""
    total = Decimal("0")
    for entry in journal.entries:
        if entry.account == account and entry.side == "debit":
            total += entry.amount
    return total


def credit_total(journal, account):
    """Sum of credit amounts posted to an account."""
    total = Decimal("0")
    for entry in journal.entries:
        if entry.account == account and entry.side == "credit":
            total += entry.amount
    return total


def net_change(journal, account):
    """Debits minus credits for an account."""
    total = Decimal("0")
    for entry in journal.entries:
        if entry.account != account:
            continue
        total += entry.amount if entry.side == "debit" else -entry.amount
    return total


def entry_count(journal, account):
    """Number of postings on an account."""
    count = 0
    for entry in journal.entries:
        if entry.account == account:
            count += 1
    return count


def codes_used(journal, account):
    """Sorted transaction codes appearing on an account."""
    seen = set()
    for entry in journal.entries:
        if entry.account == account:
            seen.add(entry.code)
    return sorted(seen)


def code_total(journal, account, code):
    """Net movement for one transaction code on an account."""
    total = Decimal("0")
    for entry in journal.entries:
        if entry.account == account and entry.code == code:
            total += entry.amount if entry.side == "debit" else -entry.amount
    return total
