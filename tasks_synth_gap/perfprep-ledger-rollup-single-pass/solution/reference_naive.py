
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
