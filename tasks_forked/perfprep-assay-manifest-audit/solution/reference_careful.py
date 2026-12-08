import io, os

TARGET = os.path.join("assay", "screening.py")

BLOCK = '''

def audit_manifest(manifest):
    """Grade every parcel on a manifest and summarise how the load came out."""
    pool = BenchPool(load_catalogue())
    entries = []
    for parcel in manifest.parcels:
        entries.append(pool.bench(parcel.grade_code).evaluate(parcel))

    counts = {}
    for verdict in entries:
        for code in verdict.flags:
            counts[code] = counts.get(code, 0) + 1
    top_flag = None
    if counts:
        top_flag = sorted(counts, key=lambda code: (-counts[code], code))[0]

    return {
        "reference": manifest.reference,
        "entries": entries,
        "holds": sum(1 for v in entries if v.status == "hold"),
        "cleared": sum(1 for v in entries if v.status == "clear"),
        "top_flag": top_flag,
    }
'''

with io.open(TARGET, "r", encoding="utf-8") as fh:
    src = fh.read()
if "def audit_manifest(" in src:
    raise SystemExit("audit_manifest already present")
with io.open(TARGET, "w", encoding="utf-8") as fh:
    fh.write(src.rstrip("\n") + "\n" + BLOCK)
print("patched", TARGET)
