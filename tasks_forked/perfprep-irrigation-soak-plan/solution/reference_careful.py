import io

PATH = "verdigris/schedule.py"

BLOCK = """

def soak_plan(manifold, requests):
    lookup = topology.build_lookup(manifold)
    rows = []
    unresolved = []
    for tag, minutes in requests:
        record = lookup.get(topology.canonical_tag(tag))
        if record is None:
            unresolved.append(tag)
            continue
        rows.append({
            "tag": record.emitter.tag,
            "zone": record.emitter.zone,
            "minutes": minutes,
            "litres": pressure.litres(record.effective_lpm, minutes),
        })
    return {"rows": rows, "unresolved": unresolved}
"""

with io.open(PATH, "r", encoding="utf-8") as fh:
    src = fh.read()
with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(src.rstrip("\n") + "\n" + BLOCK)
print("applied careful")
