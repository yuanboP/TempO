"""Self-applying careful reference: rewrite tipyard/reports.py."""

import pathlib
import re

TARGET = pathlib.Path("tipyard/reports.py")

FUNC = '''
def tonnes_by_precinct(sheet):
    n_lots = len(sheet.lot_labels)
    per_lot = [0.0] * n_lots
    for code, ticket in _coded_tickets(sheet):
        per_lot[code] += ticket.tonnes
    totals = {}
    order = []
    for code in range(n_lots):
        precinct = sheet.lot_precincts[code]
        if precinct is None:
            continue
        added = per_lot[code]
        if precinct not in totals:
            totals[precinct] = 0.0
            order.append(precinct)
        totals[precinct] += added
    result = {}
    for precinct in order:
        amount = totals[precinct]
        if amount != 0.0:
            result[precinct] = amount
    return result
'''


def _apply(text):
    pattern = r"\ndef tonnes_by_precinct\(sheet\):.*?(?=\ndef |\Z)"
    if re.search(pattern, text, flags=re.S):
        return re.sub(pattern, "\n" + FUNC.rstrip() + "\n", text, count=1, flags=re.S)
    if not text.endswith("\n"):
        text += "\n"
    return text + "\n" + FUNC.lstrip()


def main():
    original = TARGET.read_text()
    TARGET.write_text(_apply(original))


if __name__ == "__main__":
    main()
