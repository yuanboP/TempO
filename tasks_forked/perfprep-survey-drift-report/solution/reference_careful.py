
import io, os

BLOCK = """

def drift_report(previous: Sheet, current: Sheet) -> List[Dict[str, object]]:
    "Per-parcel account of what moved between two revisions."
    prior = SheetIndex.build(previous)
    drifted: List[Dict[str, object]] = []
    for parcel in current.parcels:
        before = prior.get(parcel.tag)
        if before is None:
            continue
        if before.band == parcel.band and before.weight == parcel.weight:
            continue
        drifted.append(
            {
                "tag": parcel.tag,
                "from_band": before.band,
                "to_band": parcel.band,
                "weight_delta": parcel.weight - before.weight,
            }
        )
    return drifted
"""

path = os.path.join("cartogram", "report.py")
with io.open(path, "r", encoding="utf-8") as fh:
    src = fh.read()
if "def drift_report(" not in src:
    src = src.rstrip("\n") + "\n" + BLOCK
with io.open(path, "w", encoding="utf-8") as fh:
    fh.write(src)
print("applied careful -> " + path)
