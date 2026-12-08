import io, os

TARGET = os.path.join("sortline", "reports.py")

IMPORT = "from . import routing\n"

BLOCK = """

def chute_ledger(consignment):
    "One row per parcel: its chute and its running place within that chute."
    running = {}
    ledger = []
    for parcel in consignment.parcels:
        chute = routing.chute_of(parcel, consignment.chain)
        place = running.get(chute, 0) + 1
        running[chute] = place
        ledger.append((parcel.parcel_id, chute, place))
    return ledger
"""

with io.open(TARGET, "r", encoding="utf-8") as fh:
    src = fh.read()

if IMPORT not in src:
    lines = src.split("\n")
    at = 1 if lines and lines[0].startswith('"') else 0
    lines.insert(at, "")
    lines.insert(at + 1, IMPORT.rstrip("\n"))
    src = "\n".join(lines)

if "def chute_ledger(" not in src:
    src = src.rstrip("\n") + "\n" + BLOCK

with io.open(TARGET, "w", encoding="utf-8") as fh:
    fh.write(src)

print("naive applied to " + TARGET)
