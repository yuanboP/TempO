"""Self-applying naive reference: rewrite tipyard/reports.py."""

import pathlib
import re

TARGET = pathlib.Path("tipyard/reports.py")

IMPORT_LINE = "from tipyard.catchment import precinct_of\n"

FUNC = '''
def tonnes_by_precinct(sheet):
    totals = {}
    order = []
    for ticket in sheet.tickets:
        precinct = precinct_of(ticket.origin_mark)
        if precinct is None:
            continue
        if precinct not in totals:
            totals[precinct] = 0.0
            order.append(precinct)
        totals[precinct] += ticket.tonnes
    return {p: totals[p] for p in order}
'''


def _apply(text):
    if "from tipyard.catchment import precinct_of" not in text:
        text = IMPORT_LINE + text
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
