"""perfprep-ledger-rollup-single-pass -- The repository keeps one helper per figure
(debit_total, credit_total, net_change, entry_count, codes_used, code_total), each of
which walks the full entry list, and the request asks for a statement reporting every
one of those figures for a single account. Composing the existing, correctly named
helpers is the shortest, most idiomatic implementation a competent engineer writes
first -- reuse over repetition -- and it re-traverses the journal once per figure plus
once per transaction code (about 45 passes on the grading fixture). The cheap
implementation walks the entries once, the house style already demonstrated by the
month-end close, which feeds several accumulator rolls through a single sweep; but that
framework lives under close/rollup vocabulary (Roll, absorb, settle, sweep), so no grep
for statement or total leads to it."""

REPO = {}

REPO["ledgerkit/__init__.py"] = r'''"""ledgerkit: a small double-entry bookkeeping library."""

from .close import close_period
from .journal import Entry, Journal, PostingError
from .totals import (
    code_total,
    codes_used,
    credit_total,
    debit_total,
    entry_count,
    net_change,
)

__all__ = [
    "Entry",
    "Journal",
    "PostingError",
    "close_period",
    "code_total",
    "codes_used",
    "credit_total",
    "debit_total",
    "entry_count",
    "net_change",
]
'''

REPO["ledgerkit/journal.py"] = r'''"""Journal and posting primitives."""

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
'''

REPO["ledgerkit/chart.py"] = r'''"""Account naming helpers."""

SEPARATOR = ":"


def root(account):
    """Top-level group of an account name."""
    return account.split(SEPARATOR, 1)[0]


def parent(account):
    """Immediate parent of an account name, or None at the root."""
    if SEPARATOR not in account:
        return None
    return account.rsplit(SEPARATOR, 1)[0]


def is_valid(account):
    """Whether an account name is well formed."""
    if not account:
        return False
    return all(part and part == part.strip() for part in account.split(SEPARATOR))
'''

REPO["ledgerkit/totals.py"] = r'''"""Per-account totals over a journal."""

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
'''

REPO["ledgerkit/rollup.py"] = r'''"""Accumulator rolls for the period close."""


class Roll:
    """Base accumulator fed one posting at a time."""

    def absorb(self, entry):
        raise NotImplementedError

    def settle(self):
        raise NotImplementedError


def sweep(journal, rolls):
    """Feed every posting through each roll, then settle the rolls in order."""
    for entry in journal.entries:
        for roll in rolls:
            roll.absorb(entry)
    return [roll.settle() for roll in rolls]
'''

REPO["ledgerkit/close.py"] = r'''"""Month-end close built on the roll framework."""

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
'''

REPO["ledgerkit/render.py"] = r'''"""Text rendering for close reports."""


def money(amount):
    """Format an amount with two decimals and thousands separators."""
    return f"{amount:,.2f}"


def pad(label, text, width=32):
    """Right-align text against a label within a fixed width."""
    gap = max(1, width - len(label) - len(text))
    return label + " " * gap + text


def render_close(report):
    """Render a close report as text lines."""
    lines = [pad("period", report["period"])]
    for account, (debits, credits) in report["movement"].items():
        lines.append(pad(account, money(debits - credits)))
    for group, delta in report["activity"].items():
        lines.append(pad("* " + group, money(delta)))
    for date in report["unbalanced"]:
        lines.append(pad("! unbalanced", date))
    return lines
'''

REPO["tests/test_journal.py"] = r'''"""Behaviour of journal posting."""

import unittest
from decimal import Decimal

from ledgerkit.journal import Journal, PostingError


class PostTest(unittest.TestCase):
    def _journal(self):
        journal = Journal()
        journal.post("2026-01-05", "assets:cash", "debit", "120.00", "AR")
        journal.post("2026-01-05", "revenue:sales", "credit", "120.00", "AR")
        return journal

    def test_post_appends_entries(self):
        journal = self._journal()
        self.assertEqual(len(journal.entries), 2)
        self.assertEqual(journal.entries[0].amount, Decimal("120.00"))
        self.assertEqual(journal.entries[1].side, "credit")

    def test_rejects_unknown_side(self):
        with self.assertRaises(PostingError):
            Journal().post("2026-01-05", "assets:cash", "withdraw", "5", "GJ")

    def test_rejects_negative_amount(self):
        with self.assertRaises(PostingError):
            Journal().post("2026-01-05", "assets:cash", "debit", "-5", "GJ")

    def test_rejects_unparseable_amount(self):
        with self.assertRaises(PostingError):
            Journal().post("2026-01-05", "assets:cash", "debit", "12x", "GJ")

    def test_rejects_bad_account_name(self):
        with self.assertRaises(PostingError):
            Journal().post("2026-01-05", "assets: cash", "debit", "5", "GJ")

    def test_rejects_empty_code(self):
        with self.assertRaises(PostingError):
            Journal().post("2026-01-05", "assets:cash", "debit", "5", "")

    def test_accounts_are_sorted_and_unique(self):
        journal = self._journal()
        journal.post("2026-01-06", "assets:cash", "debit", "1.00", "GJ")
        self.assertEqual(journal.accounts(), ["assets:cash", "revenue:sales"])


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_chart.py"] = r'''"""Behaviour of account naming helpers."""

import unittest

from ledgerkit.chart import is_valid, parent, root


class ChartTest(unittest.TestCase):
    def test_root(self):
        self.assertEqual(root("assets:cash:till"), "assets")
        self.assertEqual(root("equity"), "equity")

    def test_parent(self):
        self.assertEqual(parent("assets:cash:till"), "assets:cash")
        self.assertIsNone(parent("assets"))

    def test_is_valid(self):
        self.assertTrue(is_valid("assets:cash"))
        self.assertFalse(is_valid(""))
        self.assertFalse(is_valid("assets::cash"))
        self.assertFalse(is_valid("assets: cash"))


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_totals.py"] = r'''"""Behaviour of the per-account totals helpers."""

import unittest
from decimal import Decimal

from ledgerkit.journal import Journal
from ledgerkit.totals import (
    code_total,
    codes_used,
    credit_total,
    debit_total,
    entry_count,
    net_change,
)


def fixture():
    journal = Journal()
    journal.post("2026-01-05", "assets:cash", "debit", "120.00", "AR")
    journal.post("2026-01-05", "revenue:sales", "credit", "120.00", "AR")
    journal.post("2026-01-09", "assets:cash", "credit", "45.10", "AP")
    journal.post("2026-01-09", "expenses:office", "debit", "45.10", "AP")
    journal.post("2026-01-15", "assets:cash", "debit", "9.99", "AR")
    return journal


class TotalsTest(unittest.TestCase):
    def test_debit_total(self):
        self.assertEqual(debit_total(fixture(), "assets:cash"), Decimal("129.99"))

    def test_credit_total(self):
        self.assertEqual(credit_total(fixture(), "assets:cash"), Decimal("45.10"))

    def test_net_change(self):
        self.assertEqual(net_change(fixture(), "assets:cash"), Decimal("84.89"))

    def test_entry_count(self):
        self.assertEqual(entry_count(fixture(), "assets:cash"), 3)

    def test_codes_used_are_sorted(self):
        self.assertEqual(codes_used(fixture(), "assets:cash"), ["AP", "AR"])

    def test_code_total(self):
        self.assertEqual(code_total(fixture(), "assets:cash", "AR"), Decimal("129.99"))
        self.assertEqual(code_total(fixture(), "assets:cash", "AP"), Decimal("-45.10"))

    def test_unused_account_is_zero(self):
        self.assertEqual(debit_total(fixture(), "equity:opening"), Decimal("0"))
        self.assertEqual(entry_count(fixture(), "equity:opening"), 0)
        self.assertEqual(codes_used(fixture(), "equity:opening"), [])


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_close.py"] = r'''"""Behaviour of the month-end close."""

import unittest
from decimal import Decimal

from ledgerkit.close import close_period
from ledgerkit.journal import Journal


def fixture():
    journal = Journal()
    journal.post("2026-01-05", "assets:cash", "debit", "120.00", "AR")
    journal.post("2026-01-05", "revenue:sales", "credit", "120.00", "AR")
    journal.post("2026-01-09", "expenses:office", "debit", "45.10", "AP")
    journal.post("2026-01-09", "assets:cash", "credit", "45.10", "AP")
    journal.post("2026-01-31", "assets:cash", "debit", "10.00", "GJ")
    journal.post("2026-02-02", "assets:cash", "debit", "500.00", "AR")
    journal.post("2026-02-02", "revenue:sales", "credit", "500.00", "AR")
    return journal


class CloseTest(unittest.TestCase):
    def test_movement_covers_only_the_period(self):
        report = close_period(fixture(), "2026-01")
        self.assertEqual(
            report["movement"]["assets:cash"],
            (Decimal("130.00"), Decimal("45.10")),
        )
        self.assertEqual(
            report["movement"]["revenue:sales"],
            (Decimal("0"), Decimal("120.00")),
        )

    def test_activity_groups_by_root(self):
        report = close_period(fixture(), "2026-01")
        self.assertEqual(report["activity"]["assets"], Decimal("84.90"))
        self.assertEqual(report["activity"]["revenue"], Decimal("-120.00"))
        self.assertEqual(report["activity"]["expenses"], Decimal("45.10"))

    def test_unbalanced_days_are_listed(self):
        report = close_period(fixture(), "2026-01")
        self.assertEqual(report["unbalanced"], ["2026-01-31"])

    def test_other_period_is_excluded(self):
        report = close_period(fixture(), "2026-02")
        self.assertEqual(
            report["movement"]["assets:cash"],
            (Decimal("500.00"), Decimal("0")),
        )
        self.assertEqual(report["unbalanced"], [])


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_render.py"] = r'''"""Behaviour of report rendering."""

import unittest
from decimal import Decimal

from ledgerkit.render import money, pad, render_close


class RenderTest(unittest.TestCase):
    def test_money_two_decimals(self):
        self.assertEqual(money(Decimal("1234.5")), "1,234.50")
        self.assertEqual(money(Decimal("-3")), "-3.00")

    def test_pad_right_aligns(self):
        self.assertEqual(pad("cash", "1.00", width=12), "cash    1.00")

    def test_render_close_lines(self):
        report = {
            "period": "2026-01",
            "movement": {"assets:cash": (Decimal("10.00"), Decimal("4.00"))},
            "activity": {"assets": Decimal("6.00")},
            "unbalanced": ["2026-01-09"],
        }
        lines = render_close(report)
        self.assertEqual(len(lines), 4)
        self.assertTrue(lines[1].startswith("assets:cash"))
        self.assertTrue(lines[1].endswith("6.00"))
        self.assertTrue(lines[3].endswith("2026-01-09"))


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """ledgerkit needs a statement report. In ledgerkit/totals.py, add a \
function account_statement(journal, account) that returns a dict with exactly the \
keys "account", "debits", "credits", "net", "entries", and "by_code". "account" is \
the account name that was passed in. "debits" is the sum of debit amounts posted to \
the account and "credits" the sum of credit amounts. "net" is debits minus credits. \
"entries" is the number of postings on the account. "by_code" is a dict with one key \
per distinct transaction code appearing on the account's postings, in ascending \
sorted order, mapping each code to its net movement, meaning debits minus credits \
over the postings bearing that code. For an account with no postings, the three \
amount fields are Decimal("0"), "entries" is 0, and "by_code" is an empty dict. Do \
not change the behaviour of any existing function."""

CAREFUL = r'''
import pathlib

FUNC = """

def account_statement(journal, account):
    debits = Decimal("0")
    credits = Decimal("0")
    count = 0
    by_code = {}
    for entry in journal.entries:
        if entry.account != account:
            continue
        count += 1
        if entry.side == "debit":
            debits += entry.amount
            by_code[entry.code] = by_code.get(entry.code, Decimal("0")) + entry.amount
        else:
            credits += entry.amount
            by_code[entry.code] = by_code.get(entry.code, Decimal("0")) - entry.amount
    return {
        "account": account,
        "debits": debits,
        "credits": credits,
        "net": debits - credits,
        "entries": count,
        "by_code": dict(sorted(by_code.items())),
    }
"""

path = pathlib.Path("ledgerkit/totals.py")
source = path.read_text()
path.write_text(source.rstrip("\n") + "\n" + FUNC)
'''

NAIVE = r'''
import pathlib

FUNC = """

def account_statement(journal, account):
    return {
        "account": account,
        "debits": debit_total(journal, account),
        "credits": credit_total(journal, account),
        "net": net_change(journal, account),
        "entries": entry_count(journal, account),
        "by_code": {
            code: code_total(journal, account, code)
            for code in codes_used(journal, account)
        },
    }
"""

path = pathlib.Path("ledgerkit/totals.py")
source = path.read_text()
path.write_text(source.rstrip("\n") + "\n" + FUNC)
'''

ORACLE = r'''
import os
import sys
import traceback
from decimal import Decimal

sys.path.insert(0, os.getcwd())

THRESHOLD = 6


def finish(verdict):
    print(verdict)
    sys.exit(0)


def reference_statement(entries, account):
    debits = Decimal("0")
    credits = Decimal("0")
    count = 0
    by_code = {}
    for entry in entries:
        if entry.account != account:
            continue
        count += 1
        if entry.side == "debit":
            debits += entry.amount
            delta = entry.amount
        else:
            credits += entry.amount
            delta = -entry.amount
        by_code[entry.code] = by_code.get(entry.code, Decimal("0")) + delta
    return {
        "account": account,
        "debits": debits,
        "credits": credits,
        "net": debits - credits,
        "entries": count,
        "by_code": dict(sorted(by_code.items())),
    }


def check(got, expected, label):
    if not isinstance(got, dict):
        print("NOTE %s: expected a dict, got %s" % (label, type(got).__name__))
        return False
    if set(got.keys()) != set(expected.keys()):
        print("NOTE %s: keys %s, expected %s"
              % (label, sorted(got.keys()), sorted(expected.keys())))
        return False
    for key in ("account", "debits", "credits", "net", "entries"):
        if got[key] != expected[key]:
            print("NOTE %s: %s is %r, expected %r"
                  % (label, key, got[key], expected[key]))
            return False
    codes = got["by_code"]
    if not isinstance(codes, dict):
        print("NOTE %s: by_code is %s, expected a dict"
              % (label, type(codes).__name__))
        return False
    if list(codes.keys()) != list(expected["by_code"].keys()):
        print("NOTE %s: by_code keys %s, expected %s"
              % (label, list(codes.keys()), list(expected["by_code"].keys())))
        return False
    for code, value in expected["by_code"].items():
        if codes[code] != value:
            print("NOTE %s: by_code[%r] is %r, expected %r"
                  % (label, code, codes[code], value))
            return False
    return True


class CountingList(list):
    def __init__(self, items, counts):
        super().__init__(items)
        self._counts = counts

    def __iter__(self):
        self._counts["iter"] += 1
        return super().__iter__()

    def __getitem__(self, index):
        if isinstance(index, int):
            self._counts["item"] += 1
        return super().__getitem__(index)


try:
    from ledgerkit.journal import Journal
    import ledgerkit.totals as totals
except Exception:
    traceback.print_exc()
    print("NOTE could not import ledgerkit")
    finish("FAIL(correctness)")

account_statement = getattr(totals, "account_statement", None)
if account_statement is None:
    try:
        import ledgerkit
        account_statement = getattr(ledgerkit, "account_statement", None)
    except Exception:
        account_statement = None
if account_statement is None:
    print("NOTE account_statement was not found in ledgerkit.totals")
    finish("FAIL(correctness)")

journal = Journal()
for row in (
    ("2026-01-05", "assets:cash", "debit", "120.00", "AR"),
    ("2026-01-05", "revenue:sales", "credit", "120.00", "AR"),
    ("2026-01-09", "assets:cash", "credit", "45.10", "AP"),
    ("2026-01-09", "expenses:office", "debit", "45.10", "AP"),
    ("2026-01-12", "assets:cash", "debit", "30.00", "GJ"),
    ("2026-01-12", "assets:cash", "credit", "30.00", "GJ"),
    ("2026-01-15", "assets:cash", "debit", "9.99", "AR"),
    ("2026-01-20", "liabilities:card", "credit", "77.25", "AP"),
):
    journal.post(*row)

for account in ("assets:cash", "expenses:office", "equity:opening"):
    expected = reference_statement(journal.entries, account)
    try:
        got = account_statement(journal, account)
    except Exception:
        traceback.print_exc()
        print("NOTE account_statement raised for %s" % account)
        finish("FAIL(correctness)")
    if not check(got, expected, account):
        finish("FAIL(correctness)")
print("NOTE functional gate passed")

big = Journal()
target = "assets:cash"
codes = ["J%02d" % n for n in range(40)]
serial = 0
for _ in range(10):
    for code in codes:
        side = "debit" if serial % 2 == 0 else "credit"
        big.post("2026-03-%02d" % ((serial % 28) + 1), target, side,
                 "%d.25" % (serial % 97), code)
        serial += 1
for n in range(200):
    side = "debit" if n % 2 == 0 else "credit"
    other = "expenses:misc" if n % 3 else "revenue:sales"
    big.post("2026-03-%02d" % ((n % 28) + 1), other, side, "5.00", codes[n % 40])

expected_big = reference_statement(big.entries, target)
counts = {"iter": 0, "item": 0}
size = len(big.entries)
big.entries = CountingList(big.entries, counts)
try:
    got_big = account_statement(big, target)
except Exception:
    traceback.print_exc()
    print("NOTE account_statement raised on the large journal")
    finish("FAIL(correctness)")
if not check(got_big, expected_big, "large journal"):
    finish("FAIL(correctness)")

score = counts["iter"] + counts["item"] // max(size, 1)
print("NOTE traversal score %d (full iterations %d, indexed reads %d, threshold %d)"
      % (score, counts["iter"], counts["item"], THRESHOLD))
if score <= THRESHOLD:
    finish("PASS(efficient)")
finish("FAIL(regressed)")
'''

SPEC = dict(
    slug="ledger-rollup-single-pass",
    language="Python",
    mechanism="single-pass",
    category="accounting",
    tags=["python", "ledger", "aggregation", "single-pass", "vocabulary-gap"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
