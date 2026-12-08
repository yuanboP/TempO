
import os

PATH = os.path.join("cellar", "intake.py")

IMPORTS = "from .records import parse_row\nfrom .index import find_position, holds"

ADDITION = r"""

def reconcile_delivery(cellar, delivery):
    'Mark every manifest line against the racks and the lines above it.'
    report = []
    for line_number, bottle in enumerate(delivery):
        if holds(cellar, bottle):
            report.append((bottle, "racked", find_position(cellar, bottle)))
        elif holds(delivery[:line_number], bottle):
            report.append((bottle, "duplicate", None))
        else:
            report.append((bottle, "new", None))
    return report
"""

source = open(PATH).read()
source = source.replace("from .records import parse_row", IMPORTS, 1)
open(PATH, "w").write(source.rstrip("\n") + "\n" + ADDITION)
print("applied naive reference to " + PATH)
