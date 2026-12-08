
import os

PATH = os.path.join("cellar", "intake.py")

IMPORTS = "from .records import parse_row\nfrom .index import RackIndex, bottle_key"

ADDITION = r"""

def reconcile_delivery(cellar, delivery):
    'Mark every manifest line against the racks and the lines above it.'
    racked = RackIndex(cellar)
    seen = set()
    report = []
    for bottle in delivery:
        position = racked.position_of(bottle)
        if position is not None:
            report.append((bottle, "racked", position))
            continue
        key = bottle_key(bottle)
        if key in seen:
            report.append((bottle, "duplicate", None))
        else:
            report.append((bottle, "new", None))
            seen.add(key)
    return report
"""

source = open(PATH).read()
source = source.replace("from .records import parse_row", IMPORTS, 1)
open(PATH, "w").write(source.rstrip("\n") + "\n" + ADDITION)
print("applied careful reference to " + PATH)
