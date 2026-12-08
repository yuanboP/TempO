import io, os

TARGET = os.path.join("sortline", "reports.py")

BLOCK = """

def chute_ledger(consignment):
    "One row per parcel: its chute and its running place within that chute."
    grouping = consignment.grouping
    running = {}
    ledger = []
    for offset, code in enumerate(grouping.codes):
        chute = grouping.chute_at(code)
        place = running.get(chute, 0) + 1
        running[chute] = place
        ledger.append((consignment.parcels[offset].parcel_id, chute, place))
    return ledger
"""

with io.open(TARGET, "r", encoding="utf-8") as fh:
    src = fh.read()

if "def chute_ledger(" not in src:
    src = src.rstrip("\n") + "\n" + BLOCK

with io.open(TARGET, "w", encoding="utf-8") as fh:
    fh.write(src)

print("careful applied to " + TARGET)
