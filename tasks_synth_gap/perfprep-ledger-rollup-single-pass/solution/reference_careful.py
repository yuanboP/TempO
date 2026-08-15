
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
