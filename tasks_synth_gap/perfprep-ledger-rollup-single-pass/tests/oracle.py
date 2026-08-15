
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
