import io
import os

PATH = os.path.join("loomworks", "report.py")

ADDITION = """

def shed_ledger(draft):
    # One entry per pick, in treadling order.
    ledger = []
    for pick, treadle in enumerate(draft.treadling):
        row = query.shed_of(draft, pick)
        raised = tuple(end for end, up in enumerate(row) if up)
        ledger.append(
            {
                "pick": pick,
                "treadle": treadle,
                "raised": raised,
                "balance": 2 * len(raised) - len(row),
            }
        )
    return ledger
"""

with io.open(PATH, "r", encoding="utf-8") as handle:
    source = handle.read()

source = source.replace("from . import shed\n", "from . import query, shed\n", 1)

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\n") + "\n" + ADDITION)

print("applied naive reference to %s" % PATH)
